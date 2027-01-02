# Changelog

Shared change log for the just-dna module format/compiler ecosystem. Because
`just-dna-format` + `just-dna-compiler` are consumed by **just-dna-pipelines**,
**just-dna-marketplace**, and **just-dna-agents**, cross-repo integration changes are recorded
here so parallel work in the other repos isn't surprised. Newest first.

**A version heading names the release a change will ship in, not a development batch.** Entries dated
2026-08-03 carried a `0.5.1:` label for a while; at the time nothing 0.5.x had been published, all three
packages sat at `0.5.0`, and that work therefore shipped **as 0.5.0** — the label was relabelled to
match. Keep it that way: a number here should answer "which published version introduced this", and a
batch inside an unpublished release is not a version.

**0.5.0 is published** — tagged `v0.5.0` and released to PyPI on 2026-08-07 (`just-dna-format`,
`just-dna-compiler`, and `just-dna-enricher`, the last being that package's first release). Everything
below dated 2026-08-07 or earlier is in it. The next heading is therefore a real new number: additive
work — including a **new optional column or table** — is **0.6.0**, while **removing** a column,
**promoting** one to required, **retyping** one, or changing what an identity key *means* is **1.0**.
That is Principle 3 as amended on 2026-08-11; the earlier "anything that moves `artifact.digest` is
1.0" rested on a premise that expired when `content_signature` took over content identity in 0.4.1.
See [ROADMAP § 0.6](ROADMAP.md#06--what-a-minor-permits).

**That rule is about the schema surface, and the three packages version independently — so
`just-dna-enricher` can take a patch.** "Additive work is 0.6.0" sorts changes by what they do to a
compiled module's identity, which is a *format/compiler* question. Work confined to the network tier
touches no parquet, no model and no manifest field, so it can ship as an enricher patch release while
format and compiler stay where they are. The first of those is **`just-dna-enricher` 0.5.1**, whose
content is [RM38](history/ROADMAP_HISTORY_PRE_0_6.md#rm38--a-cache-for-every-gated-source-the-hosted-enricher) — a cache for the
licence-gated sources, so a hosted enricher stops fetching them live per request. This does **not**
reopen the paragraph above: that one is about labelling a batch inside an *unpublished* release, which
0.5.1 is not — 0.5.0 shipped, so 0.5.1 is a real next number rather than a name for work in progress.
**0.5.2 follows the same rule** and stretches it by one package: its ClinVar-drafting, query-shape and
cache-location work is enricher-only, and the one compiler change (a warning when
`resolve_with_ensembl=False` discards an injected `resolution.csv`) writes no parquet and moves no
signature, so `just-dna-compiler` took the patch alongside while `just-dna-format` stayed at 0.5.0.

**`main` is the patch line; minor-class work lives on the `0.8` branch (since 2026-09-25).** RM256,
RM257, RM259, RM260 and RM262 were committed to `main` on 2026-09-24/25 although each sizes as a
minor, and were moved to the `0.8` branch by a history rewrite the same evening. Their entries below
stay here because this log is shared across the ecosystem, but their code is **not on `main`** and
ships with 0.8. `main` is `v0.7.2` plus patch-scope work only. The rule is in
[RELEASE_CYCLE.md](RELEASE_CYCLE.md). The `0.8` branch merged into `main` at the 0.8.0 cut (2026-11-05).

## 2027-01-02 — RM809: hits in readable text survive an incomplete search (a minor, for 0.17)

A fresh search records which quotes it counted. An unreachable body is retried while a
quote remains open. For unanswered supplements the report names the article and suggests
`--rederive`. A failed repeat search keeps a current verdict. An abstract lookup failure
no longer blocks a body search, and editing a quote no longer triggers a count drop report.

A curator's identifiers keep their source. An unbound correction loses the digest on
compile, so reverse cannot certify it. The body reader checks whether spacing changes a
sign's role (RM820). The new refusal for an unreadable ancillary file is `file_unreadable`
(RM793).

## 2027-01-02 — RM809: completed quote searches stay pinned even without a verdict (a minor, for 0.17)

The literature pass now remembers which quotes it searched even when the article has no
retrievable text or a regex times out. An unanswered download is retried. A shorter search
that replaces a stronger verdict names the affected PMID and explains how to search again.
With `--no-fulltext`, titles and a count of zero can still be filled.

The compiler names missing pins and withholds hand corrections without their own current
digest (RM817, RM818). Both tiers compare titles without markup or punctuation. A missing
title now has its own warning, `quote_title_unknown` (RM810).

## 2027-01-02 — RM820: suspect joins in body quotes stay unchecked (a minor, for 0.17)

A number split across table cells or followed by a superscript can no longer settle a
quote on its own. The literature pass looks for a clean occurrence and still accepts a
supplement hit. More JATS inline elements keep their joined spelling. A regex miss on
plain body text stays unchecked.

The reader reports unread workbook parts and PDF annotations or filled fields (RM800).
It checks both basename uniqueness and size before skipping a ZIP member (RM803) and
shortens every escaped name in coverage (RM804). Supplement and regex limits above
86,400 seconds are refused before the run. A dead reader no longer costs the next file
its search (RM801).

## 2027-01-02 — RM795, RM793, RM816, RM792, RM799, RM794, RM811, RM791: 0.17 review round 1, the checks and schema classes (a minor, for 0.17)

Adding a companion to a module no longer invites unnecessary variants and studies stubs.
The scaffold warns if the tables still cannot form a module and reports only actual additions.
Validation and compilation check `verification.json` and explicit logs before writing (RM793).
Strict coordinate refusals say when to re-derive and when to correct the spelling (RM816).

Derived floats now fold negative zero before the first compile, so a sidecar signature and
the artifact digest can change on recompilation (RM792). Score overrides refuse unreadable
identity lists (RM799). Duplicate figures name the competing intervals in any order (RM794),
sign warnings give CSV lines even after a rejected row (RM811), and only a period prevalence
figure needs a population hint (RM791).

## 2027-01-02 — RM820: body quotes match across inline markup (a minor, for 0.17)

The literature pass ignores whitespace in literal body quotes. A regex can match either
the joined inline text or the spelling with spaces at tag boundaries. The next online
search can recover earlier misses on rows without a quote digest. Supplement searches
keep their word boundaries.

## 2027-01-02 — RM821: licence links no longer count as unread supplement files (a minor, for 0.17)

The JATS reader leaves links on `license` or inside `permissions` out of the file list.
The supplement still counts as present, and links to data outside that metadata still count.

## 2027-01-01 — RM801: supplement downloads and reading each have one time limit per article (a minor, for 0.17)

The literature pass gives all supplements of an article two minutes of parsing time together.
Use `--supplement-read-seconds` or `enrich_literature(supplement_read_seconds=…)` to change it.
The five-minute download deadline now covers the listing, every file and any fallback.
Coverage names files left unread. Quotes already found still count and other quotes stay unchecked.

## 2027-01-01 — RM818: manifest coverage counts only current quote verdicts (a minor, for 0.17)

The compiler counts authored quotes from `studies.csv`. A citation whose count disagrees or
whose digest is missing or stale contributes no checked or found quotes. For a pre-0.17
`literature.csv`, run `just-dna-enricher literature SPEC_DIR` online once and recompile
to publish coverage again.

## 2027-01-01 — RM817: moving a repeat or changing a quote and regex pairing triggers a fresh search (a minor, for 0.17)

The literature pass keeps repeated pairs in the digest because either locator can settle
a study row. Changing which rows share a hit now prompts a fresh search even at the same
count. Swapping rows or respacing a literal still costs no request.

## 2027-01-01 — RM804: coverage shortens long archive names (a minor, for 0.17)

The literature pass displays at most 160 characters per escaped archive label. A final
`…` marks a shortened name. The reader still opens the member by its full name.

## 2027-01-01 — RM803: the Europe PMC fallback skips supplements already searched (a minor, for 0.17)

After a complete PMC store listing with supplements, the pass no longer opens the files
it already read from the store when it falls back to the delivery ZIP. This leaves the remaining bytes and file
slots for the missing and failed ones, and for any file the store did not list.
A hit can still settle a quote when a versioned object failed to download.

## 2027-01-01 — RM802: checking supplement XML no longer builds an element tree (a minor, for 0.17)

The pass checks Office XML in chunks and reads Word text as it parses. It opens only stored
and deflated ZIP members, including inside Office files, so a decoder cannot inflate an
unbounded bzip2 block on Python releases affected by that behaviour.

## 2027-01-01 — RM800: coverage reports unread workbook parts and PDF attachments (a minor, for 0.17)

Workbook comments, text in drawings, images, charts, embedded files and PDF attachments
now leave unmatched quotes unchecked. Hits from cells and page text still count. Run
`literature --rederive` to repeat an earlier search.

## 2027-01-01 — RM810: title quotes are reported per study row, including offline (a minor, for 0.17)

The literature pass saves the PubMed title even when the full-text request fails.
The compiler and enricher compare each current quote with it, counting full titles and
whole-word excerpts separately. A passage
on another row no longer hides a title. The compiler warns once with `quote_is_title`. The
enricher also compares DOI-only quotes when Crossref supplies a title.

## 2027-01-01 — RM809: replacing a quote triggers a fresh check (a minor, for 0.17)

`literature.csv` now records a `quote_digest` beside the verdict. An online run checks changed
locators and refreshes older pins once. Offline, with `--no-fulltext` or if the refresh fails,
the pass keeps the stored verdict without writing a new digest. It reports stale quotes as
unexamined and the compiler warns with `quote_counter_stale`. There is no need to delete the
article row after editing a quote.

## 2027-01-01 — RM799: score overrides accept an array of authored identifiers (a minor, for 0.17)

`catalog_scores.override_rows` reads `authored_ident` from an iterable or an array with `tolist()`.
It keeps the list on the replayed term. A string, bytes or a missing cell still cannot say which alleles were authored.

## 2027-01-01 — RM798: the species warning names human dbSNP placements (a minor, for 0.17)

On a non-human module, validation and compilation now name `dbsnp` when it answered a resolution row.
A cache row with an empty authority still gives no species warning. Licence attribution is unchanged.

## 2027-01-01 — RM792: a negative zero keeps both identities on reverse (a minor, for 0.17)

The first compile now stores either sign of zero as `0.0` in these authored fields.

- `VariantRow` — `weight`, `effect_size`, `min_quality`
- `StudyRow` — `effect_size`, `age_min`, `age_max`
- `MeasureBinRow`, `ActivityPhenotypeRow`, `RepeatAlleleRow` and `HeteroplasmyRow` — `measure_min` and `measure_max` on each
- `CopyNumberRow` — `measure_min`, `measure_max`, `modifier_copy_number`
- `AlleleFunctionRow` — `activity_value`
- `PgsRow` — `match_rate_floor`

Only a module authoring `-0.0` there is affected. Recompiling it changes `content_signature` and can change
`artifact.digest`. Both now survive reverse and recompilation. Neither moved on any reference example.

## 2027-01-01 — RM816: strict coordinate refusals identify the sibling or the missing judgement (a minor, for 0.17)

At a respelled coordinate, a row with no ALT can share a refusal with a row that states
a wrong ALT. The blank row's refusal now points to that ALT. With no verdict recorded,
the refusal suggests `enrich --rederive` if the reference can judge the spelling and tells
the author what to correct if the disagreement persists. Neither the decision nor the
best-effort warning changes.

## 2027-01-01 — RM797: panel duplicate examples show the repeated keys (a minor, for 0.17)

For a panel companion such as `ancestry_people.csv`, the refusal now names the file once
and gives up to three keys in authored order. It still counts all repeats and reports one
`duplicate_row_key` finding.

## 2027-01-01 — RM796: a missing statistic stops manifest assembly (a minor, for 0.17)

The compiler now reads every statistic it takes from validation by key. If a computation
is skipped, a missing key stops the build instead of putting a zero or an empty collection
in the manifest. A panel without variants still carries every ClinVar tier at zero.

## 2027-01-01 — RM795: scaffold offers an annotation table for section facts and structural extents (a minor, for 0.17)

Asked for `heritability.csv`, `condition_facts.csv` or `sv_extents.csv` alone, `scaffold` now
explains why the table needs company and offers `variants.csv` with its `studies.csv`.
When the plan already has an annotation table these companions add nothing.

## 2027-01-01 — RM794: the duplicate figure refusal names the competing intervals (a minor, for 0.17)

One median age can be reported with its middle half or its 95% confidence interval.
When two rows for that age give different intervals, `duplicate_row_key` now names both
and asks the author to choose one. The grouping rule is unchanged.

## 2027-01-01 — RM793: an unreadable readme stops the compile before the first write (a minor, for 0.17)

A selected `README.md` with no read permission used to pass validation and leave a partial
artifact when copying failed. The shared ancillary check now reports `file_unreadable`
through both commands before the compiler creates the output directory. The same check
covers an explicit readme path. Logo and provenance failures keep their own codes.

## 2027-01-01 — RM791: a missing period draws a warning (a minor, for 0.17)

For a `period_prevalence` figure in `condition_facts.csv`, name the period in `population`.
Both modes of validation and compilation now count rows with that cell empty in one
`period_prevalence_missing_population` warning. A filled cell is free text, so the compiler
cannot check what period it describes.

## 2027-01-01 — RM811: validate and compile warn about opposite signs on one row (a minor, for 0.17)

A row could say `risk` in `state` and `protective` in `direction` without a warning. Both commands now
report `state_direction_disagree` for that conflict and `clin_sig_opposite_sign` when a clinical call
opposes a stated effect or an affirmative `pathogenic` or `benign` flag. The clinical combination can
be intentional when the traits differ. Both findings stay warnings under `strict`. They change no
cells or digests. Older readers that enforce the closed warning vocabulary reject either new code
in `warnings_summary`.

## 2027-01-01 — RM814: the index link to RM789 opens its entry on the documentation site (a patch, for 0.16.1)

The index row of RM789 linked a heading holding `<dimension>` in angle brackets. The repository's link test keeps that word in the
heading's anchor and the documentation site drops it, so the link passed the test and opened the top of the page on the site. The heading
now says `dimension` without the brackets, and both agree. The other two notices of the strict build stay as they are: both links sit
inside a consumer's report, which is kept as it was written, and the link test exempts them for that reason
([RM814](ROADMAP.md#rm814--three-document-links-point-at-headings-that-moved-rm789s-worksheet-and-the-archived-suggestions-naming-rm84-and-rm16)).
Documentation only: no package changes.

## 2027-01-01 — RM813: the ClinPGx oversized-field test no longer depends on which test ran before it (a patch, for 0.16.1)

`csv.field_size_limit` is one setting for the whole process, and building a ClinPGx snapshot raises it. One case of
`enricher/tests/test_draft_read_errors.py` wrote a field just over the limit in force and then built a snapshot, so the field was
oversized only when an earlier test in the same worker had already built one: run alone, the case failed. Every test of that file now
runs at the builder's limit and puts the previous one back
([RM813](ROADMAP.md#rm813--the-clinpgx-oversized-field-test-depends-on-the-process-wide-csv-field-limit-an-earlier-test-left-behind)).
Tests only: no package changes.

## 2027-01-01 — `v0.16.0`: format, compiler, enricher 0.16.0 (a minor, the `0.16` branch)

**Cut on 2027-01-01** from the `0.16` branch with `main` merged in. An even minor (features and the maintainer's
decisions): its row's 42 items, with three more in part (RM653's part 3, RM751's `haplotypes.csv` half and RM771's first
two parts, all three still open), after two review rounds (round 1 on 89b727aa, round 2 on 4a077ce1) and a last read of
RM808's two passes. The consumers' preview, INTEGRATION_0_16 at 89b727aa, was sent on 2026-12-30; INTEGRATION_0_16 § 4
names what changed since. RM674 and RM785 were built and taken out again by round 2, for 0.17. A tic minor: the
maintainer publishes it.

- **Versions and floors (one number per cut):** format 0.16.0, compiler 0.16.0, enricher 0.16.0; floors compiler `just-dna-format>=0.16.0`, enricher `just-dna-format>=0.16.0`, enricher `just-dna-compiler>=0.16.0`, enricher `just-dna-compiler[compat]>=0.16.0`. Third-party floors and PyPI's latest at the cut: no third-party floor moved. PyPI's latest at the cut is 0.15.3 for all three.
- **Old-reader breaks: raise the format floor first.** New closed members (INTEGRATION_0_16 § 1, the checked table):
  the statistic `auc` (RM653); the warning codes `logo_magic_mismatch` (RM764), `derived_rows_of_another_species`
  (RM741), `trait_category_unused` (RM648, RM763) and `condition_source_terms_unknown` (RM763), which a 0.15 reader
  refuses in `compilation.warnings_summary`; and every member of the eight vocabularies the two trait tables bring
  (`condition_interval`, `condition_kind`, `condition_statistic`, `condition_unit`, `heritability_kind`, `trait_bound`,
  `trait_match`, `trait_status`). A 0.15 row model refuses `ancestry` = `multi` (RM732) and the optional `phenotype`
  (RM653) in `score_references.csv`, and a 0.15 compiler refuses a `covariate=constant` row (RM757; its reader is
  `just-prs>=0.12.9`). A 0.15 compiler knows neither trait table nor the ancestry panel's tables. The new error codes
  (`score_auc_phenotype_unmatched`, `score_identity_auc_phenotype`, `logo_unreadable`) are bound by no file.
- **The release record** (`RELEASE_RECORDS["0.16.0"]`): two measurements against published 0.15.3 (polars 2.2.0 on
  both sides). Over this tree's 29 reference modules, 27 compare and none moves on any axis; `gnomad_ancestry_panel`
  (new in 0.16) and `rs334_dosage` (its `score_references.csv` states `ancestry` = `multi`) are unmeasured, since 0.15.3
  compiles neither. A second sweep over `v0.15.3`'s `rs334_dosage` spec shows the one declared change:
  `score_references.parquet` gains `phenotype` (RM653), so `parquet_schema` and `parquet_bytes` move there and
  `content_signature` does not.
- **The derivation record** (`DERIVATION_RECORDS["0.16.0"]`): six tables. `resolution.csv`, all three for
  `enrich --rederive` (RM747's insertion half: `judged_coordinate` binds every stated ALT list; RM783: every ALT list
  stated at a coordinate is judged, so `authored_event` can move both ways; RM745: a species placement of a multi-base
  substitution is read against the whole reference span, and a row whose only locus was refuted is deleted by hand).
  `literature.csv` (RM789: a worksheet whose declared range is narrower than its cells; `literature --rederive` finds
  the quote a settled miss recorded). RM744 on `frequencies.csv`, `clinical_assertions.csv` and the two concordance
  tables: a GRCh38 locus off the primary assembly is no longer asked about; the first two merge, so delete the row and
  re-run, and the concordance tables are rewritten by the next run. RM808, RM674 and RM785 reach no published table.
  The record's comment names every other item and why it corrects no derived row.
- **Reviews:** two rounds (RELEASE_CYCLE § Minors, step 5) and a last read. Round 1 on 89b727aa: sixteen fixes built
  before the cut (RM775 to RM790), the other classes placed in 0.17 (RM791 to RM804), in 0.18 (RM805) or parked (RM806,
  RM807). Round 2 on 4a077ce1: three classes. RM674 was taken out, and RM785 with it, with equality to 0.15.3 at a
  mirrored site as the definition of done (`enricher/tests/test_mirror_matrix.py`); RM808 repaired what RM783 broke
  beside a positionless scoring term. The same reviewer read RM808's two passes and found every strict outcome right;
  the one residue was a refusal's words, reworded. The pm's audit passes with them (history/ROADMAP_0_16.md).
- **Known issues** (INTEGRATION_0_16 § 3): at a mirrored indel site a homozygous longer insertion can be filled on the
  deletion's locus, as in 0.15.3 (RM674, 0.17); a supplement search skips workbook comments, text boxes, images, charts
  and embedded files, and files attached to PDFs, without naming them as unread (RM800, 0.17); a table printed as an
  image on a PDF page that also has text is outside the search. Kept on purpose: under `strict`, a second
  `variants.csv` row stating a wrong ALT at the first row's coordinate is refused where 0.15.3 compiled it.
- **Residuals:** RM674 and RM785 (0.17); RM791 to RM804 (0.17) and RM805 (0.18), the review's placed classes; RM806,
  RM807 and RM812 parked; RM813 and RM814 for 0.16.1; RM815 unsized; the open parts of RM653, RM751 and RM771; the rest
  each in its entry (ROADMAP_HISTORY § The 0.16 minor).
- **Gates at the cut:** the full suite on the `0.16` branch at 287d7f6f (16664 passed, 181 skipped; the two tests
  reading this then-unfilled line deselected as known red, and green on the commit that fills it); ruff, ruff format,
  the key type gate, mypy and the strict docs build green in the same acceptance run.

## 2026-12-30 — RM808: a respelled variant beside a positionless scoring term compiles again (a minor, for 0.16)

When a variant gives a shifted coordinate and leaves `alts` blank, the enricher now
checks that coordinate even if a scoring term for the same rsID lists ALTs without
a position or at the resolution table's own position and reference base. An earlier
0.16 build left the verdict empty and `compile --strict` refused the variant.
The variant now also compiles when the scoring term gets a verdict at another
coordinate or names a different ALT, while a second variant stating a wrong ALT
at the same coordinate still fails strict compilation. Its refusal says to correct the
ALT, also when the table records only a scoring term's verdict at another coordinate.
Run `enrich --rederive` with the reference available and recompile.
If the ALT is wrong, the strict refusal now tells the author to correct it because
re-deriving alone cannot clear the disagreement.

## 2026-12-30 — RM674: mirrored indels keep their 0.15.3 placement (a minor, for 0.16)

RM674 and RM785 left 0.16 after review round 2. At rs746071566, 0.15.3 compiles the
ordinary `A/A, A/L, L/L` set in the two orders starting with `A/L`, where `L` is the
longer insertion. The reviewed build refused all six orders in both modes. RM674
returns in 0.17 against the matrix in `enricher/tests/test_mirror_matrix.py`.

## 2026-12-30 — RM783: rows at one coordinate share a verdict through agreeing ALTs (a minor, for 0.16)

A blank ALT no longer makes a strict compile depend on row order. The enricher checks
each list, including a scoring term's, then checks each member of an agreeing list.
If only `GG` explains a shifted insertion, `GG` and `GG,A` both pass and an edit to
`A` alone fails. The verdict records only `GG`. Run `enrich --rederive` and recompile
to replace verdicts written by an earlier 0.16 build.

## 2026-12-30 — RM780: the trait tables explain what each choice means (a minor, for 0.16)

The schema reference and the field descriptions shown by `describe` explain the choices for
both tables. An author can now tell when to say nobody published an estimate and when the
reason for its absence is unknown.

## 2026-12-30 — RM779: a zero in either trait table keeps its identity on reverse (a minor, for 0.16)

A script can write `-0.0` for a share, figure, interval end or age limit. Both tables store it
as zero on the first compile, so reversing and recompiling keeps the digest and content signature.

## 2026-12-30 — RM778: the compiler checks section names only where a table can use them (a minor, for 0.16)

A score or repeat module with no annotation table that takes a category no longer draws
`trait_category_unused` for a section fact. A table that takes categories still gets the check
even when every row leaves the section blank.

## 2026-12-30 — RM777: a condition fact names the trait it compares and the source that withheld a count (a minor, for 0.16)

An empty trait means the section itself. Only `same` can describe that match. A row marked
`withheld` must name or cite the source that suppressed the count.

## 2026-12-30 — RM776: the upgrade note names the eight CSV files 0.16 takes over (a minor, for 0.16)

If you kept a private file under one of the new names, rename it or convert its columns.
The [upgrade note](INTEGRATION_0_16.md#behaviour-changes) also explains what a 0.15 compiler
leaves out. The compiler's handling of files is unchanged by this documentation fix.

## 2026-12-30 — RM775: an age range can stand without a mean or median (a minor, for 0.16)

A condition fact needs a statistic only when it states a central age. An author can record
a range alone or explain why an age is missing without guessing which statistic to name.
Kinds other than ages still refuse a statistic.

## 2026-12-30 — RM790: scripts calling the literature pass have a documented startup guard (a minor, for 0.16)

Put the call under `if __name__ == "__main__":` so a child reading a PDF or matching a
pattern on Python 3.14 does not run it again. The upgrade note and enricher reference
also explain which files count toward the 200-file limit and where a workbook or PDF
can still hide a quote. This changes the guidance only.

## 2026-12-30 — RM789: a worksheet's declared range no longer hides cells (a minor, for 0.16)

The literature pass reads the cells present in each worksheet in both the value and
formula views. A short range used to turn a hit outside it into a miss. An overwide
range could make the reader fill out every row to column XFD. Use `literature --rederive`
to repeat a pinned search.

## 2026-12-30 — RM788: a folder packed into a tar supplement can complete a search (a minor, for 0.16)

The literature pass skips directory entries in `.tgz` and `.tar.gz` supplements as it
does in a ZIP. A directory used to leave every miss open even after the reader searched
all its files. Links, devices and sparse files still count as unread.

## 2026-12-30 — RM787: an unrecognized image in PMC's store keeps a quote miss open (a minor, for 0.16)

Only an image that JATS identifies as an article figure can be left out of the search.
The pass reads inline supplement links too. Other images appear under `unsupported type`,
including all images when BioC supplied the body. A hit in a readable table still counts.

## 2026-12-30 — RM786: a mapping on another assembly no longer counts against a good placement (a minor, for 0.16)

When Ensembl places an rsID on the module's assembly, a mapping elsewhere no longer puts it in
`partially_withheld_rsids` or logs it as withheld. If no locus survives on the module's assembly,
the enricher still reports the other mapping under `other_assembly` in `withheld_rsids`.

## 2026-12-30 — RM784: a shared structural extent keeps the variant's key and position (a minor, for 0.16)

Adding a haplotype leaves the three join cells in `sv_extents.parquet` as 0.15 wrote them for
a matching variant. Only an extent with no matching variant takes its key and position from
haplotypes. Readers match a haplotype by chromosome, start and its defining allele.

## 2026-12-30 — RM782: readers know which coordinate to multiply by an axis's correction (a minor, for 0.16)

The field description and reading guide now say to multiply the coordinate of the genome being
placed by the published `correction` on that axis. Group centroids and reference people keep their
positions. The factor is independent of `singular_value`. An empty cell leaves the coordinate alone.

## 2026-12-30 — RM781: ancestry sites require two distinct sequences (a minor, for 0.16)

A panel counts copies of its alternate allele. In both modes, validation and compilation now
refuse a symbolic allele or an alternate identical to the reference even when their case differs.
`ancestry_site_allele` reports the affected rows once per table. Insertions and deletions spelled
in bases still compile.

## 2026-12-30 — RM761: an ancestry reference panel joins the reference examples (a minor, for 0.16)

`reference_examples/gnomad_ancestry_panel/` is the corpus's first module whose only tables
are a reference panel: it carries `ancestry_markers.csv` and `ancestry_groups.csv` and nothing
else, no variant, gene or genotype row of any kind, so a detector's panel is shown to compile,
reverse and recompile alone under `strict`. Being the first such module it found one defect:
`manifest.stats.clin_sig_counts` and `clin_sig_variant_counts` were published empty for a module
with neither a variant row nor a gene-bearing table, where every tier is promised as a key. They
now carry every tier at zero; no other reference example's manifest moves. It is the worked example for D43 — published counts about a group are
annotation, and the genome under test never enters the module. 78 sites of chromosome 22,
picked by `scripts/build-ancestry-example.py` from the local Ensembl snapshot and gnomAD's
per-group counts rather than copied from another project's panel. Indexed as
REFERENCE_EXAMPLES § 18, pinned by `compiler/tests/test_gnomad_ancestry_panel_example.py`.

## 2026-12-29 — RM774: literature searches supplements packed in an archive (a minor, for 0.16)

A publisher can pack tables and papers in a `.tgz`, `.tar.gz` or `.zip`. The literature
pass now searches each regular file separately, even when Europe PMC delivers the archive
inside its own ZIP. It opens one level in memory and names unread files as `ARCHIVE/MEMBER`.
The article's byte allowance covers unpacking. The pass searches up to 200 files across
all the article’s archives. Packed PDFs share time limits. An incomplete search
keeps hits and leaves misses open. Existing answers wait for `literature --rederive`.

## 2026-12-29 — RM653: a model can report an AUC for each outcome class (a minor, for 0.16)

A `score_references.csv` row can give the area under the ROC curve for one multinomial outcome
against all the others, including the reference class. An identity score can give an AUC without
a class. Readers placing a score on a distribution skip these rows. Changing a bound score’s terms
withholds its published AUC too. Reverse recovers every authored row.

## 2026-12-29 — RM660: class models draft from long supplements (a minor, for 0.16)

`draft-model-terms` accepts a class, variant and estimate per row. Declare the equations
in order and mark each intercept. The same model produces the same draft from either layout.

## 2026-12-29 — RM731: species placement returns the reasons it withheld mappings (a minor, for 0.16)

`EnrichmentResult.withheld_rsids` groups rsIDs with no new row by cause.
`partially_withheld_rsids` reports the same causes where a sibling placement survived.
Both use the counts behind the warnings. Nothing changes in the manifest.

## 2026-12-29 — RM732: a score's reference distribution can say it comes from a pooled cohort (a minor, for 0.16)

`score_references.csv` had no word for a cohort of several ancestries, so its row left `ancestry` empty, as an unstated one does. It now takes `multi`,
the member `pgs.csv` already has. Empty means unstated. Neither matches any one person's ancestry.

## 2026-12-29 — RM755: a non-commercial CPIC draft can take the curation alone (a minor, for 0.16)

`draft --use non-commercial --no-definitions` records the declaration on `cpic` without drawing the
PharmVar-derived tables. With neither flag about definitions, the declaration still decides. An explicit
`--definitions` requires a non-commercial declaration before the first fetch.

## 2026-12-29 — RM745: Ensembl species placement checks multi-base substitutions (a minor, for 0.16)

The species client reads the whole reference span once when any ALT has the same length as REF.
A disagreement and an unreadable span both withhold the locus. The warning counts them separately
even when another placement survives.

## 2026-12-29 — RM744: source queries skip recorded GRCh38 alt, patch and decoy loci (a minor, for 0.16)

The enricher uses the compiler's `usable_loci` when asking a source about a recorded coordinate.
It counts off-primary exclusions separately. Earlier answers remain in the merged tables, since the
source gave no new answer about those loci.

## 2026-12-29 — RM762: a PCA panel can carry published reference people (a minor, for 0.16)

A module can carry site loadings, numbered axes and reference people's singular vector entries,
alone or alongside marker frequencies. The compiler checks that the two halves agree on shared
alleles and that every list fits its index. Groups can keep the source’s broader label even when
none of the five superpopulations fits. Both site tables stay out of resolution.
A panel with people whose axes are not unit vectors is refused, since a lost row or another scale would place people wrongly without an error.

## 2026-12-29 — RM751: structural extents can describe haplotype alleles (a minor, for 0.16)

An `sv_extents.csv` row can give the tolerance for a symbolic `haplotypes.csv` allele.
Several star alleles can share it. Validation and compilation check the resolved site,
and a consumer can join the extent to the defining allele in `haplotypes.parquet`.

## 2026-12-29 — RM747: an ALT edit invalidates a verdict on a spelled allele (a minor, for 0.16)

The enricher records the whole sorted ALT list with each new verdict that has one. Editing
`A>AT` to `A>ATT` can no longer carry agreement over to the longer insertion. Older keys
without an ALT still work for spelled alleles. Run `enrich --rederive` to judge them afresh.

## 2026-12-29 — RM748: `spec_tables` refuses a spec that will not load (a minor, for 0.16)

`content_signature` has raised `SpecError` on a missing, unreadable or invalid `module_spec.yaml` since 0.15. `spec_tables`, which returns the
rows that signature hashes, still read them under GRCh38 with no defaults folded, so a per-row comparison worked on rows the signature would
never hash. It now raises the same error.

## 2026-12-29 — RM746: one function reads a bound model's overrides back from the artifact (a minor, for 0.16)

Replaying a score from `model_terms.parquet` needed a step by hand: clear a `ref` that resolution had filled, or validation fails.
`catalog_scores.override_rows` does it, and SCHEMAS.md's recipe calls it.

## 2026-12-29 — RM750: a silent haplotype pair is no longer called a contradiction (a minor, for 0.16)

Two warnings about haplotype pairs that cannot be told apart said the rows disagree, also for a group listed only because one pair leaves out
a drug, trait or context. Such groups are now counted apart, under "nothing conflicts". Real conflicts keep their text.

## 2026-12-29 — RM752: a duplication matches a module's row from 60 % overlap (a minor, for 0.16)

`sv_call_verdict` answered *unknown* for nearly half of the published extents of common duplications, because it held them to the 0.7
measured on deletions. They now match from `SV_DUPLICATION_OVERLAP_MATCH`, 0.6, measured on 6,967 common duplications
([probes/SV_EXTENT_THRESHOLDS.md](probes/SV_EXTENT_THRESHOLDS.md)). Some *unknown* answers become a match and none becomes a no. The price is
stated there: 12.6 % of those duplications also match a different event, up from 9.3 %. Deletions, inversions and insertions do not change.

## 2026-12-29 — RM763: a report can carry cited population figures for a condition (a minor, for 0.16)

`condition_facts.csv` carries prevalence, past diagnoses, cumulative incidence and ages at first
record or onset. Each figure keeps its source unit, population, endpoint and release. A suppressed
count stays empty through compile and reverse. A named source needs its annotation licence row.
Shares may be printed per 100, 1,000, 10,000 or 100,000, and a range the source gives without a middle value is kept as one (RM771).
People on record within a period are told apart from people who have the condition now, and an age at diagnosis from an age at first record (RM773).

## 2026-12-29 — RM648: a report can carry a cited heritability estimate (a minor, for 0.16)

`heritability.csv` lets a curator distinguish a point, a range and a limit, and say why a figure
is absent. Both new tables contribute to content identity, round-trip through their own parquets
and warn once per table about sections the module does not use.

## 2026-12-29 — RM761: an ancestry reference panel can stand alone as a module (a minor, for 0.16)

A panel can now carry per-group allele counts and calls, or frequencies alone, with an explicit group
index and optional fitted parameters. Compilation and reverse preserve unknown list members. The panel
contributes to content identity without sending its sites to the enricher for variant lookups.

## 2026-12-29 — RM770: workbook supplements reject XML declarations of document types and entities (a minor, for 0.16)

The literature pass checks every XML part of an `.xlsx` before reading cells. A DTD or
entity declaration leaves the whole file unread, as it does in Word supplements. The
check and both workbook views share one charge for each expanded part.

## 2026-12-29 — RM768: validate and compile refuse an unreadable logo before writing output (a minor, for 0.16)

Both modes report `logo_unreadable` when the selected logo cannot be read. The same
read checks the image prefix. A readable mismatch still draws only a warning.

## 2026-12-29 — RM757: a local identity score can start at its published constant (a minor, for 0.16)

An unbound identity model can carry one nonzero `covariate=constant` beside its loci.
The constant survives reverse and shifts the analytic mean without changing the SD.
Use `just-prs>=0.12.9` to read such modules. Earlier versions refuse the whole module.

## 2026-12-29 — RM764: validate and compile warn when a logo's bytes contradict its extension (a minor, for 0.16)

A JPEG named `logo.png` now draws `logo_magic_mismatch` once from each command, even under
`strict`. The compiler checks only the leading bytes and ships the file unchanged. The warning
gives authors notice of the 1.0 refusal. The format tier now publishes `manifest.IMAGE_MAGIC`,
and the compiler's `LOG_IMAGE_MAGIC` still names the same table.

## 2026-12-29 — RM743: direct HLA name checks respect the module's species (a minor, for 0.16)

Both public IPD-IMGT/HLA name checks refuse an animal module before consulting a human
reference. The pass registry test follows calls to references and clients through helpers.

## 2026-12-29 — RM741: validation and compilation flag derived rows of another species (a minor, for 0.16)

A dog module can still carry human gene metrics from before the author declared the dog.
Both modes now warn once per affected table with `derived_rows_of_another_species`, naming
the sources and module taxon. No row is removed. Attestation records remain outside the check.

## 2026-12-29 — RM742: the three tiers read an unstated species consistently (a minor, for 0.16)

`spelling.module_taxon` takes the stated taxon first and otherwise reads the assembly.
When neither answers, the compiler withholds human advice and human-only passes warn before
continuing. A stated taxon that contradicts the build stops those passes.

## 2026-12-29 — RM670: literature searches Word supplements (a minor, for 0.16)

The supplements extra reads `.docx` with the standard library. A quote can span runs in a
paragraph or appear in a table, note, header, footer or text box. The reader charges the
expanded parts to the article and reports content it could not search. A partial search
can confirm a quote and leaves misses unchecked.

## 2026-12-29 — RM767: literature reads supplements from PMC's open store first (a minor, for 0.16)

The literature pass searches every version in PMC's open store and falls back to Europe PMC
when the store cannot supply the files. Coverage distinguishes an absent article from a store
outage and names the versions. Empty files have their own reason. A slow PDF reader is stopped
after 60 seconds so the pass can search the next file.

## 2026-12-30 — RM809, first half: the title warning says to delete the citation's row (a patch, for the next one after 0.15.3)

`just-dna-enricher literature` warns when a paper's quotes are only its title, and says to replace them. A pinned row of `literature.csv` is
refetched only when the number of quotes changes, so the replaced quote kept the title's result: a passage found nowhere in the paper was still
reported as found. The warning now adds the missing step, deleting that row before the next run. The defect itself is fixed in 0.17
([RM809](ROADMAP.md#rm809--a-quote-replaced-by-another-keeps-the-old-ones-verdict-so-a-passage-that-is-not-in-the-paper-is-reported-as-found)).

## 2026-12-28 — `v0.15.3`: format, compiler, enricher 0.15.3 (a patch, on `main`)

**Cut on 2026-12-28** on `cut/0.15.3` off `main`, merged at `4ff43042`, **published** to PyPI on 2026-12-29 from `653ed3bb` (the
lead, under D3; two docs-only commits after the merge), tag `v0.15.3`; the six files' SHA-256 match PyPI's. All three packages, for ten items: the nine small classes 0.15's reviews left
(RM733 to RM740 and RM749) and RM765, which halves the CPU a `jdf1` pin costs from columns. Most are a value that was lost or
passed without a word: a surplus cell, an unreadable variant, an edited licence, a resumed download with no `ETag`, a `~/` path.

- **Versions and floors (one number per cut):** format 0.15.3, compiler 0.15.3, enricher 0.15.3; floors compiler `just-dna-format>=0.15.3`, enricher `just-dna-format>=0.15.3`, enricher `just-dna-compiler>=0.15.3`, enricher `just-dna-compiler[compat]>=0.15.3`. No runtime third-party floor moved; building the enricher from source now pins `mypy-protobuf==5.1.0` (RM749). PyPI's latest at the cut is 0.15.2 for all three.
- **Old-reader breaks:** none. No closed vocabulary gained a member, nothing was retyped and no public name was added.
- **The release record** (`RELEASE_RECORDS["0.15.3"]`): a measured zero. 28 reference modules under published 0.15.2 and this
  tree, from one spec root, moved on no axis. RM737's markers are in the JSON Schema alone.
- **The derivation record** (`DERIVATION_RECORDS["0.15.3"]`): examined, and empty. The enricher's items change a refusal, a
  printed line, a path or a lookup's key, and no value a pass writes.
- **Known issues:** INTEGRATION_0_15 § 3 stands. A `LICENSE.txt` edited while a snapshot publish runs can still go out under
  the old pin (RM766).
- **Residuals:** RM766, from RM740. None from the other nine.
- **Gates at the cut:** the full suite on the cut branch at 0dfa08e5 (15592 passed, 177 skipped, one red; the two tests
  reading this then-unfilled line deselected as known red, and green on the commit that fills it). The red was two `assert`s
  RM736 left in shipped code, now a raised `TypeError`. The suite was not run whole again on the branch: the 36 test files that
  touch that module's surface were (1878 passed), with ruff, ruff format, the key type gate, mypy (234 files) and the strict docs
  build, all green on the fixed tree. The 32 cache-lane gates and CI
  (`ci.yml`, the whole suite on 3.13 and 3.14) green at `653ed3bb`.

## 2026-12-28 — RM765: computing a `jdf1` pin from columns takes less CPU time (a patch, for 0.15.3)

`scoring_digest_columns` now validates `start`, `coefficient` and `rsid` one column at a time and writes
their canonical strings directly. The same scores give the same pins. A bad cell in one of those
columns still raises pydantic's `ValidationError`, now with its zero-based index in the column.

## 2026-12-28 — RM733: the two score digests refuse one bad cell with one exception type (a patch, for 0.15.3)

`scoring_digest_columns` now raises pydantic's `ValidationError` for a bad allele, a non-finite coefficient or
a half-stated placement, as `scoring_digest`'s rows do. It raised a plain `ValueError` there. A `ValidationError`
is a `ValueError`, so existing handlers still catch it. No digest changes.

## 2026-12-28 — RM734: a partial draft refuses a row longer than its header (a patch, for 0.15.3)

`append_partial_rows` now raises `DraftError` when an existing row has more cells than the header, naming the file,
the line and the surplus, in `append_rows`' own words. It used to rewrite the file without the extra cell and say
nothing. The file is left as it was, and a dry run refuses it too. A trailing comma still passes.

## 2026-12-28 — RM735: `gwas-summary-stats` prints the unreadable variants and what its counts are out of (a patch, for 0.15.3)

The command now names each variant whose window holds a ragged line, under `unreadable, neither found nor absent`,
and prints the found count out of every variant test asked (`1 of 2 variant test(s) found`). Before, such a variant
was only in the Python result. A script matching `N variant test(s) found` must allow for the `of M`.

## 2026-12-28 — RM737: scoring and resolution misses report their first release (a patch, for 0.15.3)

`base.field_first_seen` now reports `0.12.0` for `ModuleManifest.scoring`, every field of `Scoring`
and `BoundScore`, and `Compilation.resolution_misses`. The release-tag check now follows the models
inside `ModuleManifest` and requires a marker for every field introduced from 0.10.0 onward.
The markers change only JSON Schema metadata. Compiled manifests stay the same.

## 2026-12-28 — RM738: a resumed download needs the same `ETag` back (a patch, for 0.15.3)

When a download breaks off and resumes on a strong `ETag`, the partial reply must now repeat that `ETag`. One that
leaves it out starts the download over. Before, a missing `ETag` counted as a match, so a server that ignored the
condition while the file changed at the same length could leave a file joined from two versions. No server was seen
doing this. A resume conditioned on `Last-Modified` works as before.

## 2026-12-28 — RM739: CPIC's CC0 tables are named, so a new one is refused until classified (a patch, for 0.15.3)

The `cpic` lane now names the four tables read under CC0: alleles, diplotypes, genes and recommendations. They were
"every table except the allele definitions", so a table added later would have been open to a commercial read
without anyone checking its terms. No table's terms change today.

## 2026-12-28 — RM749: `~/` in a cache variable names one directory everywhere (a patch, for 0.15.3)

A cache variable starting with `~/` is now expanded where it is read, so `cache status`, every resolver, the
downloads and the answer store agree on the directory. Before, `cache status` expanded a lane's variable and the
resolvers did not, so a lane could read as present while `enrich` did not find it. This covers each lane's own
variable, `JUST_DNA_PIPELINES_CACHE_DIR` and the answer store's. The answer store and the two direct downloads now also
respect `PYTHON_DOTENV_DISABLED`, as the resolvers do. Separately, building the enricher from source now pins
`mypy-protobuf` to 5.1.0, as it already pinned `grpcio-tools`.

## 2026-12-28 — RM740: snapshot plans verify pinned licence bytes (a patch, for 0.15.3)

The enricher refuses a snapshot whose `LICENSE.txt` has changed since the build and reports the
recorded and actual digests. An Atlas client factory now gets a `ValueError` when it constructs
a `ClientAbsence` with an unknown skip. A spelling such as `no-credential` is stored as
`no_credential`. The ClinVar rebuild's recovery command now asks for a VCV XML URL recent enough
to pass the publication check. The standalone download still defaults to the monthly file.
The ClinPGx comment now explains why deletion checks need the sibling calls.

## 2026-12-28 — RM736: joined GWAS trait IDs match themselves again (a patch, for 0.15.3)

The GWAS Catalog reader again finds `EFO_0004611,EFO_1` when asked for that same `efo_id`.
It compares all the tokens in one ID together, in `key_curie` order. GTEx lookups now trim
stored gene IDs and tissue names and apply the same whitespace and Unicode case rules to
tissues on both sides. For columns compared byte for byte with a normalized probe, `members`
now keeps the stored spelling, as the SQL does. No snapshot needs rebuilding.

## 2026-12-28 — `v0.15.2`: format, compiler, enricher 0.15.2 (a patch, on `main`)

**Cut on 2026-12-28** on `cut/0.15.2` off `main`, merged at `7aefe84e`, **published** to PyPI on 2026-12-28 (the lead, under
D3), tag `v0.15.2`; the six files' SHA-256 match PyPI's. All three packages, for five items since 0.15.1. RM758 warns about variant facts
in a module that names no variant; RM756 and RM760 stop at an Atlas key that is rejected or restricted and record it as a
missing credential; RM759 corrects `faf95`'s description; RM752's first part puts the measured structural-variant extents
into the tests and the texts.

- **Versions and floors (one number per cut):** format 0.15.2, compiler 0.15.2, enricher 0.15.2; floors compiler `just-dna-format>=0.15.2`, enricher `just-dna-format>=0.15.2`, enricher `just-dna-compiler>=0.15.2`, enricher `just-dna-compiler[compat]>=0.15.2`. No third-party floor moved. PyPI's latest at the cut: format 0.15.0, compiler 0.15.0, enricher 0.15.1.
- **Old-reader breaks:** none. No closed vocabulary gained a member, nothing was retyped and no public name was added.
- **The release record** (`RELEASE_RECORDS["0.15.2"]`): a measured zero. 28 reference modules under published 0.15.0 and
  this tree, from one spec root, moved on no axis. RM758's warning lands only in a module that names no variant, and no
  reference module is one.
- **The derivation record** (`DERIVATION_RECORDS["0.15.2"]`): examined, and empty. RM756 and RM760 move only the
  verification record of `check_variant_impact`; no derived table moves.
- **Known issues:** INTEGRATION_0_15 § 3 stands. An overlap of 0.7 is too strict for duplications (RM752): more answers read
  unknown than should, never a wrong no, until 0.16 moves it to 0.6.
- **Residuals:** none from RM756, RM758, RM759 and RM760. RM752 stays open for its second part, in 0.16.
- **Gates at the cut:** the full suite on the cut branch at 52acc5e4 (15455 passed, 177 skipped, one red; the two tests
  reading this then-unfilled line deselected as known red, and green on the commit that fills it). The red was a link
  RM758's entry carried into ROADMAP_HISTORY (`test_doc_links`), fixed in the same commit as this line and green there. Ruff,
  ruff format, the key type gate, mypy (234 files) and the strict docs build green, run by hand after the red; the 32
  cache-lane gates and CI (`ci.yml`) green at `7aefe84e`.

## 2026-12-28 — RM756: a rejected Atlas key stops refinement (a patch, for 0.15.2)

`check_variant_impact` now stops as soon as the Atlas rejects the key. A rejection on the first
request records `skipped: no_credential`, just like a missing key. Every straddling allele keeps
its snapshot interval and there are no spurious `refused` findings. If the key fails later,
the record keeps the earlier results and only the remaining alleles go unanswered for lack of
a credential. A refusal about one variant still applies to that variant alone.

## 2026-12-28 — RM760: a restricted Atlas key is read as a credential problem too (a patch, for 0.15.2)

A key restricted to other services, addresses, referrers or apps now ends `check_variant_impact`'s refinement as
`skipped: no_credential`, as an invalid one does (RM756), and the detail names the reason. The five reasons come from
Google's published list, not from a restricted key tried on the Atlas. A disabled key has no reason of its own in that
list and still reads as a refusal unless the Atlas answers `UNAUTHENTICATED` or one of the six.

## 2026-12-28 — RM759: `faf95`'s description no longer says a source reports only one (a patch, for 0.15.2)

`FrequencyRow.faf95` said the source reports one value, null on every other group. That is true of gnomAD's API,
which the enricher asks, and not of gnomAD's VCF, which publishes one per group. The description, SCHEMAS and
ENRICHER now say both. No value, check or artifact changes: several `faf95` on one allele were always accepted,
and the BA1 lint already reads the largest.

## 2026-12-28 — RM752: structural call tests cover the measured extents (a patch, for 0.15.2)

The `sv_call_verdict` tests now cover the seven gnomAD deletions and the published duplication,
inversion and insertion extents from the [probe](probes/SV_EXTENT_THRESHOLDS.md). The second duplication
and inversion extents give unknown. The shorter insertion gives no. The reference now distinguishes
truvari's 7 % on Ensembl's dbVar regions of every type from 23 % on calls of the same type.
No verdict changes in this patch. The duplication match threshold moves from 0.7 to 0.6 in 0.16.

## 2026-12-28 — RM758: variant facts warn when the module names no variant (a patch, for 0.15.2)

Removing the last variant used to silence the warning about frequency rows left behind. Now
`validate` and `compile` each report `derived_row_orphan` once per affected table in both modes.
The same fix covers clinical assertions, both clinical concordance tables, GWAS effects and summary
statistics, and Open Targets. Unplaced rsIDs still leave coordinates unknown, and an omitted gene
still gives the gene checks nothing to compare. The parquet bytes and signatures stay the same.

## 2026-12-27 — `v0.15.1`: enricher 0.15.1 (a patch, on `main`)

**Cut on 2026-12-27** on `cut/0.15.1` off `main`, merged at `e57f6097`, **published** to PyPI on 2026-12-27 (the
lead, under D3) from `38568134`, tag `v0.15.1`; the two files' SHA-256 match PyPI's. The enricher alone, for two items since 0.15.0 (the pm, 655433345):
RM754 counts a CPIC recommendation's genes from `lookupkey`, so phenytoin's and fosphenytoin's CYP2C9-and-HLA-B advice is
no longer drafted as CYP2C9's alone; RM753 reads CPIC's single-gene implication text, so `cpic build` and live drafts
work again.

- **Versions and floors (one number per cut):** format 0.15.0, compiler 0.15.0, enricher 0.15.1; floors compiler `just-dna-format>=0.15.0`, enricher `just-dna-format>=0.15.0`, enricher `just-dna-compiler>=0.15.0`, enricher `just-dna-compiler[compat]>=0.15.0`. No third-party floor moved. PyPI's latest at the cut is 0.15.0 for all three.
- **Old-reader breaks:** none. No closed vocabulary gained a member and nothing was retyped. One public method was
  added: `recommendation_scope(gene, drug)` on `CpicClient` and `CpicSnapshotClient`, which RM754's `draft` had read
  under a private name. Acceptance found it (`test_injected_client_reads`), with `0.15.1` missing from
  `test_first_seen`'s release list; both fixed on the cut branch.
- **The release record** (`RELEASE_RECORDS["0.15.1"]`): none is written. The compiler did not move, so nothing
  compiles differently, and format and compiler stay at 0.15.0.
- **The derivation record** (`DERIVATION_RECORDS["0.15.1"]`): examined, and empty. `needs_rederive("0.15.0",
  "0.15.1", table)` is `False` for every table: both items change what the CPIC readers, the `cpic` builder and `draft`
  answer, and drafting appends, so no derived table moves.
- **Known issues:** INTEGRATION_0_15 § 3 stands for the rest; RM753 and RM754 close the two CPIC issues 0.15.0 named.
  The `cpic` snapshot was rebuilt with 0.15.1 and republished right after the publish (`cpic_snapshot_1e49c41a9993`,
  on the pm's D41 sign-off, 655533207), so released enrichers that pull it stop drafting phenytoin as CYP2C9's alone.
- **Residuals:** none. RM753 and RM754 close with none.
- **Gates at the cut:** the full suite on the cut branch at 7d43b584 (15424 passed, 176 skipped; the two tests
  reading this then-unfilled line deselected as known red, and green on the commit that fills it; the first run, at
  5e175d19, was red on two, `test_injected_client_reads` and `test_first_seen`'s release list, fixed in dcf4b2b9 and
  7d43b584); ruff, ruff format, the key type gate, mypy (234 files) and the strict docs build green in the same
  acceptance run. CI at the merge `e57f6097` was red on `test_triage_tools` (two status lines of an earlier docs commit
  on main, 9310fe52, lacking the release-class token), fixed in `38568134`; the dists were rebuilt there
  (byte-identical), the 32 cache-lane gates passed there, and CI (`ci.yml`) went green there after a rerun of the
  pytest jobs, whose first attempt failed fetching the Atlas protos (GitHub 503).

## 2026-12-27 — RM753, RM754: CPIC accepts single-gene text and withholds advice that depends on HLA status (a patch, for 0.15.1)

`cpic build` and live drafts accept a single implication text when `lookupkey` names one gene.
On a joint row the refusal names the recommendation id. The builder now counts and retains every
lookup gene, including HLA genes without a phenotype. A fresh draft with the corrected snapshot
or live data names HLA-B and withholds phenytoin and fosphenytoin advice for CYP2C9 alone.
An allele-only drug such as abacavir gets its own explanation.

Drafting matches activity scores within each phenotype and population. Conflicting advice for
the same score is withheld and reported even on older snapshots. Refresh the CPIC snapshot when
the rebuilt file is available and review existing drug rows against a fresh draft. The append-only
drafter cannot remove an earlier recommendation. No schema or vocabulary changes.

## 2026-12-27 — `v0.15.0`: format, compiler, enricher 0.15.0 (a minor, the `0.15` branch)

**Cut on 2026-12-27** from `cut/0.15.0` (the `0.15` branch at 2cdc9051 with `main` merged in), merged at `4336992c`,
**published** to PyPI on 2026-12-27 (the lead, under D3), tag `v0.15.0` on `6474bf62` (the merge plus a seat's notes
commit); the six files' SHA-256 match PyPI's. An odd minor (fixes and
decided work): its row's 42 items, three of them canceled (RM282, RM309, RM709), after two review rounds (round 1's four
reports on 4cb0af04, round 2 on the merged fixes), and the consumers' preview, INTEGRATION_0_15 at 11806eca, sent on
2026-12-25; INTEGRATION_0_15 § 4 names what changed since. RM747's symbolic half and RM724's code shipped too; RM747 stays
open, and RM724 closed once its card was uploaded after the publish. Published by the lead under D3, a tac minor.

- **Versions and floors (one number per cut):** format 0.15.0, compiler 0.15.0, enricher 0.15.0; floors compiler `just-dna-format>=0.15.0`, enricher `just-dna-format>=0.15.0`, enricher `just-dna-compiler>=0.15.0`, enricher `just-dna-compiler[compat]>=0.15.0`. Third-party floors and PyPI's latest at the cut: no third-party floor moved. PyPI's latest at the cut is 0.14.4 for all three.
- **Old-reader breaks: raise the format floor first.** New closed members (INTEGRATION_0_15 § 1): the warning codes
  `breed_on_human_module` (RM687), `sv_extent_describes_nothing` (RM688), `resolution_off_primary` (RM707) and
  `haplotype_multiple_bases` (RM716), and the verification skips `no_credential` (RM689) and `no_client` (RM711), which a
  0.14 reader refuses in `verification.json` and in a manifest carrying the record. A 0.14 spec reader refuses a
  `studies.csv` stating `breed`; a 0.14 compiler does not know `sv_extents.csv` and drops it, moving
  `content_signature`, and a 0.14 publisher's allow-patterns have no `sv_extents.parquet`. The new error codes
  (RM688's three, RM693's `not_utf8` and `csv_malformed`) are bound by no file.
- **The release record** (`RELEASE_RECORDS["0.15.0"]`): a measured zero against published 0.14.4 over this tree's 28
  reference modules (polars 2.2.0 on both sides): no axis moved on any. No measured module carries `sv_extents.csv`, a
  `breed`, several bases per haplotype position or an off-primary answer, so 0.15's new surfaces and warning codes
  reach none; RM723's cyp2d6_structural licence rows are a spec edit, the same on both sides.
- **The derivation record** (`DERIVATION_RECORDS["0.15.0"]`): two corrections. `resolution.csv` (RM699: a recorded
  row counts as placed only on the module's own assembly; RM700: a species placement of a substitution is written only
  after its reference base is read; RM701: rows for variants no longer authored are pruned; RM747: a symbolic allele's
  recorded `authored_event` binds its ALT list) and `gwas_summary_stats.csv` (RM695: an indel matched in the study's
  other-then-effect order only; the table merges, so delete and re-run). RM721's CPIC terms are not recorded: a
  re-draft keeps a pre-0.15 licence row and reports it, so no re-run corrects one. The record's comment names every
  other item and why it corrects no derived row.
- **Reviews:** two rounds (RELEASE_CYCLE § Minors, step 5). Round 1, four reports on 4cb0af04: seven classes fixed
  before the cut (B1-a, a phase group lost to RM708's context rule; B1-b, `signature` printing a hash for an unreadable
  spec; the species refusal naming the pass's own leftover rows; GWAS A's `no_study` and `refused`; lanes L1's `.env`
  readers; format C2, `sv_call_verdict` refusing an extent of another variant; C3's recipe text); the rest placed in the
  patch after 0.15.0 or in 0.16. Round 2, one reviewer on the merged fixes (4cb0af04..b719156f): R2-1 (a 416's and a
  408's reason), R2-2 (the species advice printed only by a refusal), RM747's symbolic half and two note slips, all
  built before the cut. The pm's audit passes with them (history/ROADMAP_0_15.md).
- **Known issues** (INTEGRATION_0_15 § 3): CPIC's phenytoin and fosphenytoin advice is read as CYP2C9's alone, so a
  draft drops HLA-B*15:02's "do not use" (RM754, high), and CPIC's live API answers with a text the reader refuses
  (RM753), both fixed in 0.15.1; human facts written before a species is stated survive, and a strict
  compile can publish them (the refusal names only the rerun pass's files); `spec_tables` still reads a spec
  `content_signature` refuses (RM748, 0.16); the `phase` and `identical` warnings say a silent pair disagrees (RM750,
  0.16).
- **Residuals:** RM751 and RM752 (RM688's: extents for `haplotypes.csv` and copy-number rows; the unmeasured
  duplication, inversion and insertion thresholds), RM747's insertion half and RM724's card upload; the rest each in
  its entry (ROADMAP_HISTORY § The 0.15 minor).
- **Gates at the cut:** the full suite on the cut branch at cec153f3 (15399 passed, 176 skipped; the two tests
  reading this then-unfilled line deselected as known red, and green on the commit that fills it); ruff, ruff format,
  the key type gate, mypy (234 files) and the strict docs build green in the same acceptance run; the 32 cache-lane
  gates and CI (`ci.yml`, run by hand: the notes commit on top carried `[skip ci]`) green at `6474bf62`.

## 2026-12-27 — RM723: the four CPIC examples separate curation from allele definitions (a minor, for 0.15)

All four examples now record CPIC's curation under CC0-1.0. The activity bins in
`cyp2d6_structural` come from diplotypes alone, so its manifest now reports
`sources.commercial_use=true`. The other three examples carry `cpic_definitions` and remain
non-commercial. `cyp2c9_warfarin_grch37` also keeps its ClinPGx restriction.

Only `sources.parquet` changed in each artifact. The source signature and artifact digest moved
in all four. The authored tables, content signatures and resolution signatures stayed the same.

## 2026-12-27 — RM747: editing a symbolic deletion's length invalidates its recorded verdict (a minor, for 0.15)

Changing `<DEL:926>` to `<DEL:500>` no longer carries the old `same_event` into a strict compile.
When any authored ALT is symbolic, the enricher records the ALT list in `judged_coordinate` and
the compiler checks it before applying the verdict. Spelled-out insertions keep their existing keys.

For a module enriched with 0.14.4 that records a symbolic deletion, run
`just-dna-enricher enrich --rederive` once before compiling strictly. The old key omitted the ALT.
If the stated length still disagrees with the resolved deletion, the verdict remains `undecided`
and strict compilation still refuses the row.

## 2026-12-27 — 0.15 review round 2, R2-2: only a species refusal prints advice to delete files (a minor, for 0.15)

When `enrich` skips human sources for a stated animal species, its warning and any strict
error about unresolved variants no longer tell the author to delete files. The CLI still
prints the advice when a pass refuses the module at the species gate. Python callers
can read it separately on `SpeciesMismatch.advice`.

## 2026-12-27 — 0.15 review round 2, R2-1: GWAS unread reasons distinguish empty files from interrupted reads (a minor, for 0.15)

When the host returns 416 for a range starting at byte zero, `SummaryStatsResult.unread_reasons`
now reports `mismatch`, just as it does for an empty streamed file. A 416 for a later block or a
resume, a 416 with no readable request range and a request timeout (408) now give `unreachable`.
A fresh run may succeed. The client's retries and the exceptions raised in strict mode are unchanged.

## 2026-12-26 — 0.15 review round 1, lanes L1: rsID lookups and the published release check read the nearest `.env` (a minor, for 0.15)

When only `.env` sets the cache base or the Ensembl rsID index directory, `lookup_loci` now looks
where `cache status` does. A missing index gives a rebuild instruction for that same place.
An explicit `rsid_index` still takes precedence. The published release check in
`cache rebuild --dry-run --publish` also reads `HF_TOKEN` from `.env`. Neither lookup exports
the file's settings.

## 2026-12-26 — 0.15 review round 1, species 1: a species refusal names sidecars left by earlier runs (a minor, for 0.15)

When a human-only pass refuses an animal module, it names its existing sidecars with rows,
counts the rows and tells the author to delete files from human runs before compiling.
This also applies when the assembly is known to be non-human and the species is missing.
For `verification.json` the count covers only that pass's checks. The refusal writes nothing.
Even a strict compile can still publish human facts from a pass the author never reruns.

## 2026-12-26 — 0.15 review round 1, B1-b, C2, C3: signatures refuse unreadable specs and structural extents match the variant (a minor, for 0.15)

`content_signature` now raises the loader's error when `module_spec.yaml` cannot be loaded.
`just-dna-compiler signature` prints the diagnosis to stderr and exits 1 without a digest.

`sv_call_verdict` refuses an extent whose stated start or contig disagrees with the variant row.
`chr2` and `2` agree. The consumer guide now selects an extent by `variant_key` and the case-folded
allele, so an authored `<del:926>` still matches `<DEL:926>`.

## 2026-12-26 — 0.15 review round 1, B1-a: a missing context again flags an ambiguous diplotype (a minor, for 0.15)

When one pair covers a trait, drug or clinical context that another pair omits, the second
pair's claim there is unknown. `validate` and `compile` again warn for these `phase` and
`identical` groups, even when the pairs agree everywhere else. The `open` comparison still
uses only shared contexts. Recompile early 0.15 modules to restore the missing groups in
`compilation.diplotype_ambiguities` and refresh the warning counts.

## 2026-12-26 — 0.15 review round 1, GWAS A: unread studies tell callers when to retry (a minor, for 0.15)

`SummaryStatsResult.unread_reasons` and `gwas-summary-stats` now distinguish three kinds of 404.
A missing study record gives `no_study`. Check the accession for a typo or a withdrawn study.
A missing `harmonised/` folder gives `not_published`, as do a record without a folder and a listing
without a harmonised file. A listed index or data file that returns 404 gives `mismatch`.

Other 4xx responses give `refused` unless the host retired the endpoint (410) or throttled the
request (429). A file whose size or ETag changed during the read gives `unreachable` and is worth
trying again. A file that ends inside a gzip member stays `mismatch`. Exception types are unchanged.

## 2026-12-26 — RM724: the CPIC dataset card gives the terms for each table (a minor, for 0.15)

`cpic publish --dry-run` now shows the README that will accompany the snapshot. It lists CPIC's
curation tables under CC0 and keeps PharmVar's bar on sale for `allele_definitions.parquet`.
`cache rebuild --publish` uses the same card. The full download still needs `--use non-commercial`.

## 2026-12-26 — RM727: `alphagenome check` gives each unrefined variant the recorded skip reason (a minor, for 0.15)

When the Atlas client cannot open, `VariantImpactResult.unanswered` and the command's
`no answer` counts now give the same reason as `verification.json`. An unusable key gives
`no_credential` and a failed connection gives `unreachable`; the defensive `retired` arm would give
`retired`. A missing client still gives `no_client`. The snapshot intervals stand in every case.

## 2026-12-26 — RM728: Python callers can tell why a pass refused a species (a minor, for 0.15)

`SpeciesMismatch.cause` is `species_unstated` when a human-only pass needs a species
declaration on a known non-human assembly. It is `taxon_outside_coverage` when the pass
cannot cover the stated taxon. The message and `declined` stay as before. Only a stated
taxon lets `enrich` try species-specific placement.

## 2026-12-25 — RM721: CPIC recommendations can be drafted for commercial use (a minor, for 0.15)

`draft` can now take CPIC's allele functions, phenotypes and prescribing recommendations under
CC0 with commercial or unstated use. The CPIC function check also accepts either declaration;
`pgx --use commercial` still refuses on its PharmVar leg unless `--no-pharmvar` is passed.
CPIC updates its allele definitions from PharmVar, so only a non-commercial draft reads them.
Either definition table adds a restricted `cpic_definitions` row to `licensing.csv`. The whole
snapshot stays gated. Re-running a draft keeps and reports an older restricted `cpic` row.
ClinPGx and PharmVar keep their restrictions.

## 2026-12-25 — RM717: diplotype ambiguity groups include differences in drug advice (a minor, for 0.15)

Two pairs that fit the same unphased genotype can share a phenotype yet differ in `response`
or `recommendation_strength` for the same trait, drug and clinical context. Either difference
now counts in the comparison described under RM708. Recompile to refresh
`compilation.diplotype_ambiguities` and the corresponding warning counts.

## 2026-12-25 — RM711: `alphagenome check` records why the Atlas client could not open (a minor, for 0.15)

A failed connection now records `unreachable` in `verification.json`. A `retired` arm stands beside it
for a connect step that reports a retired method; today's `connect` asks no method, so a method the
Atlas retired shows per variant as `retired` in `unanswered` instead. A missing or unloadable
Atlas client records `no_client`, with the remedy in `detail`. The same skip covers a Python
caller that supplies no client and a factory that returns `None`. The CLI still records
`no_credential` for an unusable key and `offline` for an offline run. A 0.14 reader needs a
format upgrade to read `no_client` in the file or in a manifest carrying that record.

## 2026-12-25 — RM716: the diplotype ambiguity check uses every base a haplotype lists at one position (a minor, for 0.15)

Older modules sometimes give a haplotype A and G at one position in separate `haplotypes.csv`
rows. The compiler used to keep only the last base when comparing diplotypes. Recompile to see
the pairs it missed in `compilation.diplotype_ambiguities`, under `open`. Both `validate` and
`compile` warn `haplotype_multiple_bases` even in strict mode. The rows stay where the author
put them. Move the bases to `haplotype_open_positions.csv` once all your consumers read it.

## 2026-12-25 — RM715: direct model frequency lookups check the module's species (a minor, for 0.15)

Calling `model_frequencies` directly on a module that states a non-human species now raises
`SpeciesMismatch` before reading model terms or asking gnomAD to place an rsID, even when
the module names GRCh38. The `frequencies` command already checked species in `enrich_frequencies`.

## 2026-12-25 — RM713: `gwas-summary-stats` counts studies and groups unread ones by reason (a minor, for 0.15)

`gwas-summary-stats` now shows the total read and a few studies with their read methods. Each reason
for leaving studies unread gets one line with its count, the total unread and examples pairing each
accession with its explanation. The full lists remain available in `SummaryStatsResult`.
Each variant list now states its total, and a refusal of malformed study accessions shows a few
with the total instead of all of them.

## 2026-12-25 — RM714: ClinVar rebuilds choose the newest weekly or monthly VCV XML (a minor, for 0.15)

`cache rebuild --only clinvar` checks both ClinVar listings and reports when it has to fall back
to the monthly file. A newer VCF can still come with older citation evidence. Both the publish
and its dry run now refuse older VCV XML, naming the local and published dates. If either date
is unknown, the report says which one and leaves the comparison open.

## 2026-12-25 — RM718: GWAS associations and GTEx lookups use the declared keys (a minor, for 0.15)

`read_associations` and `lookup_eqtl` now build their probes and SQL predicates from the
snapshot key registry. The GWAS Catalog batch still requires the `rs` prefix and uses a hash
join. GTEx still accepts a versioned or unversioned gene ID and returns the tissue name as
GTEx spells it. Neither lookup changes the shape of its answer.

## 2026-12-25 — RM285: MITOMAP's starred VUS keeps its panel rating (a minor, for 0.15)

`mitomap build` now records `uncertain_significance` for `[VUS*]` and keeps the star in both
`status` and `status_bracket`. Earlier snapshots counted that bracket as withheld. Rebuild
`mitomap`, then `mitomap_miss`, to draft a starred call when ClinVar lacks the event.
`[VUS+]` and `[VUS-]` still withhold. Unrated misses remain counted and undrafted.

## 2026-12-25 — RM719: exported variables win inside `.env` values (a minor, for 0.15)

With `JUST_DNA_PIPELINES_CACHE_DIR=${ROOT}/cache`, the enricher uses the exported `ROOT` as it did in
0.14, even if `.env` defines it too. Credentials read through `locations.env_value` now follow the
same rule. An empty export wins too. Reading a value still exports nothing.

## 2026-12-25 — RM710: cache lookups leave the host's environment alone (a minor, for 0.15)

The enricher still finds cache paths in the nearest `.env`, including one above a worktree.
Resolving a cache or asking for its default directory no longer exports that file's keys into
`os.environ`. An exported cache setting still wins, even when empty. Hosts that relied on the
side effect can call `locations.load_env()` explicitly.

## 2026-12-25 — RM705: local GTEx builds date the notice and snapshot publishers require pinned licences (a minor, for 0.15)

`gtex-eqtl build --source DIR` fills the acknowledgement from the UTC build date before hashing
`LICENSE.txt`. Snapshot planning, rehearsal and publication refuse a missing licence file when
`release.json` sets `license_sha256`. The GWAS Catalog fixture now documents its bulk release,
REST records, constructed ancestry stage and terms. `cache rebuild --source gwas_catalog=DIR` and
`gtex_eqtl=DIR` take the release folder their builders read, checked before the run starts. A live
probe shows the GWAS Catalog API answers a merged rsID only by its literal links, as the offline
reader does, so that reader is unchanged.

## 2026-12-25 — RM704: `draft-gwas --include-flank` leaves the gene empty on flank stubs (a minor, for 0.15)

For a variant drawn because the queried gene is the closest, the run's notes still name that
gene and `GwasDraftResult.drawn` still says `flank`. Only variants mapped inside the queried gene
get its name in `variants.csv`. Drafting again leaves existing rows untouched, so review any
gene cells filled by earlier flank drafts.

## 2026-12-25 — RM700: species placements check a substitution's reference base (a minor, for 0.15)

Before writing a single-base substitution to an animal module's `resolution.csv`, `enrich` now
reads the base at that position from Ensembl on the module's assembly. A disagreement or an
unreadable base withholds that placement. Other verified placements for the rsID still stand.
An ordinary run reuses recorded answers. Use `--rederive` to check them again.

## 2026-12-25 — RM698: the GWAS summary statistics block reports its first release (a minor, for 0.15)

`base.field_first_seen` now reports `0.14.0` for `ModuleManifest.gwas_summary_stats` and for
`signature`, `sources` and `row_count` on `GwasSummaryStats`. Only the model metadata changes.
Compiled manifests stay the same.

## 2026-12-25 — RM706: human-only passes refuse a known non-human build with no stated species (a minor, for 0.15)

On a dog module with `genome_build: ROS_Cfam_1.0` and no `species`, `gene-metrics` used to warn
and could still write human gnomAD scores. Human-only passes now stop and name the line to add,
`species: 9615` in this case. An explicit null counts as missing. The refusal leaves the spec
untouched and carries no `SpeciesDecline`. Even `enrich` stops before asking Ensembl. The compiler
still accepts the same specs.

## 2026-12-25 — RM695: GWAS summary statistics distinguish insertions from mirrored deletions (a minor, for 0.15)

`gwas-summary-stats` now matches an indel only when the study's other and effect alleles match
REF and ALT respectively after trimming. A study reporting only the mirrored event gives
`other_alleles` and contributes no row for that variant. Equal-length alleles still match in either
order. A rerun keeps existing rows, so regenerate affected `gwas_summary_stats.csv` tables from
the original studies and recompile to remove any mirrored matches made by 0.14.

## 2026-12-25 — RM707: stale GRCh38 placements no longer add weights on alt contigs (a minor, for 0.15)

The compiler skips alt, patch and decoy loci in `resolution.csv` before filling positions or
expanding an rsID. One `resolution_off_primary` warning counts the skipped rows and points to
`enrich --rederive`. Recompiling an affected module removes the extra `weights.parquet` rows
and changes `artifact.digest` while preserving the authored `content_signature`. Allele membership
skips the same rows, so an allele only an alt contig carried no longer passes a strict check.

## 2026-12-25 — RM693: unreadable spec files name the file and the cause (a minor, for 0.15)

`validate` and `compile` report `not_utf8` for a table or `module_spec.yaml` that fails to decode,
with the first bad byte's offset from the start of the file. A CSV parser failure such as a field
over the size limit gets `csv_malformed` and the parser's reason. Drafters give the same diagnosis
through their own exceptions, including when `draft-gwas` reads existing rsIDs on a dry run.

## 2026-12-25 — RM692: GWAS Catalog context and link lookups use the declared keys (a minor, for 0.15)

A host reading `KEY_COMPARES` can now find the same GWAS Catalog contexts and links as the drafter.
Gene symbols compare by `gene_key` on both sides, including Unicode whitespace. The rsID lookups
accept bare numbers, and a trait matches any `efo_id` in the list by `key_curie`. The registry also
describes GTEx's versionless Ensembl gene IDs and tissue names. Both lanes remain local.

## 2026-12-25 — RM702: direct PGS Catalog preparation checks the module's species (a minor, for 0.15)

`catalog_terms.prepare_catalog_terms` now raises `SpeciesMismatch` on a module stating a
non-human taxon before reading score files or asking the PGS Catalog or its mirror.
`enrich` already declines human sources before it calls this pass.

## 2026-12-25 — RM701: species placement drops machine rows for deleted variants (a minor, for 0.15)

When `enrich` writes a non-human module's `resolution.csv`, it now reports and removes machine
placements for variants no table names. Hand placements for those variants stay in the file alone.
If a variant changed keys, the old key's rows go, including hand placements. A lookup that could
not be answered still leaves the current subject's recorded rows intact.

## 2026-12-25 — RM697: an invalid species id no longer triggers a missing-id error (a minor, for 0.15)

When a spec or manifest pairs `species_name` with a quoted taxon id such as `"9615"`, the
reader reports only that `species` must be an integer. It reserves `species_name requires species`
for a label whose id is omitted or null.

## 2026-12-25 — RM709 canceled: a phased rule with one variant is reachable, and a test now pins it (a minor, for 0.15)

The compiler tests now check the same two genotype selectors with and without `phase=trans`.
One variant can supply the target allele on both copies of a gene. The phased rule therefore
passes strict validation and round-trips, while the ordinary `min_count=2` rule warns and
fails under `--strict`. Compiler behaviour is unchanged.

## 2026-12-25 — RM703: ClinPGx warns again when a genotype cannot fit the cited deletion (a minor, for 0.15)

After a direct genotype miss, `enrich_clinpgx` checks the pair before using the cited deletion's
evidence level. At F508del, `A/ATCT` still reaches the level check and `A/G` now warns in both
modes. Identical single bases such as `G/G` remain eligible because ClinPGx alone cannot tell
the check which base anchors the deletion.

## 2026-12-25 — RM691: GWAS summary statistics report why each study went unread and bound reading time (a minor, for 0.15)

`SummaryStatsResult.unread_reasons` gives one reason per accession beside the sentences in `unread`.
A strict refusal caused only by outages or retired endpoints raises `SummaryStatsUnavailable`.
`gwas-summary-stats` takes `--run-seconds` and `--study-seconds`, and a Python caller can also stop
the run with an event. In best effort, a stopped read leaves completed studies and their licences intact.

## 2026-12-25 — RM696: species lookup falls back to the assembly when it cannot read the compiler stamp (a minor, for 0.15)

When no species is stated, `module_species` and `species_from_fields` now use the assembly
for a nonblank stamp they cannot order, including the compiler's own `just-dna-compiler unknown`.
An unrecognized build then returns `unknown`. An absent or blank stamp still gives the legacy
human default. `release_version` still refuses an unreadable stamp.

## 2026-12-25 — RM682: readers can compute a Catalog score’s `jdf1` pin from columns (a minor, for 0.15)

`just_dna_format.pgs.scoring_digest_columns` takes the six term columns as Python sequences, with
`pgs_id` and `source_build` alongside them to check that the terms belong together. It gives the same
pin as `scoring_digest` without constructing a `CatalogScoreTermRow` per term. It needs no table library.

## 2026-12-25 — RM689: `alphagenome check` distinguishes a missing key from an offline run (a minor, for 0.15)

When threshold refinement needs an Atlas client and `ALPHAGENOME_API_KEY` is unset or blank,
`verification.json` now records `skipped="no_credential"`. With a key set and still no client, the
record keeps `offline` for now (RM711). A host can find those checks without parsing `detail`. The
sentence and each variant's `no_client` reason stay the same. An explicit `--offline` still
records `offline`. Readers need format 0.15 to accept the new skip reason.

## 2026-12-25 — RM686: `enrich` says when a declined run had no subjects (a minor, for 0.15)

After a species decline, the `fully_resolved: True` line now says `no subjects` when there were none.
It used to read the same as a run where the author had supplied every position. The new optional
`EnrichmentResult.subjects` counts distinct variant keys on every run, including those already placed.
The flag itself is unchanged.

## 2026-12-25 — RM680: readers can replay a bound model's overrides with the compiler's own rule (a minor, for 0.15)

`just_dna_format.catalog_scores.effective_terms(base_rows, override_rows)` returns the terms a bound
identity model sums and their `effective_signature`. A reader can check that signature against the
manifest before scoring. The compiler uses the same result for its signature, redundancy counts
and analytic reference. The Catalog base and authored overrides still travel separately. `term_locus` is
the key an override addresses a term by, public so the compiler can share it.

## 2026-12-25 — RM699: animal modules ask again when a recorded answer belongs to another build (a minor, for 0.15)

A GRCh38 position or `not_found` left in `resolution.csv` before the author declared a dog
module's species used to prevent `enrich` from asking Ensembl's dog. The species pass now asks
again without `--rederive` when no answer matches the module's build. Offline or after a decline,
the old position stays on disk and the rsID stays unresolved. Strict mode refuses the gap.
The human resolver's carry-forward is unchanged.

## 2026-12-25 — RM708: a pair's name alone no longer makes its diplotype ambiguous (a minor, for 0.15)

CPIC writes the pair's name into `conclusion` even when two pairs have the same phenotype. The
compiler now compares `phenotype`, `direction` and `clin_sig` in each shared context, using the
conclusion only where the phenotype is absent. This corrects the 0.14 finding for `phase`,
`identical` and `open` groups. Recompile to refresh `compilation.diplotype_ambiguities` and the
corresponding warnings. The diplotype rows and their authored conclusions stay intact.

## 2026-12-25 — RM690: bulk downloads resume after a connection breaks (a minor, for 0.15)

A host that drops a large download part-way through can now send just the remaining bytes on the next
attempt. Every builder using `net.stream_to_file` gets the same check. The response must continue at the
first missing byte of the same file, or the download starts over. The digest covers the whole file.
If a GWAS Catalog download still fails, the error points to `--source <release folder>` for a local build.

## 2026-12-25 — RM675: an override naming an excluded table says why the table is outside the overlay (a minor, for 0.15)

An `overrides.csv` row naming `clin_sig_authority_calls.csv` now tells the author to record their
answer on `clin_sig_concordance.csv` and explains why the archive's call must stand. Each excluded
table has its own explanation in `just_dna_format.overrides.NON_OVERRIDABLE_TABLE_REASONS`.
An unknown name still gets the list of allowed tables. The set of valid overrides is unchanged.

## 2026-12-24 — RM688: when a sample's structural call is a row's allele, and how exact a paper's extent was (a minor, for 0.15)

Built on a branch off 0.14 and placed in 0.15 by D39. A new optional table, `sv_extents.csv`, keyed by variant and
allele, states how exactly a paper placed a `variants.csv` row's structural allele: a range for `start`, a range for the
length, and `contained_counts` (does a larger call covering it count). It compiles to `sv_extents.parquet`, which keeps
the authored cells for `reverse` and adds the described row's `variant_key`, `variant_chrom` and `variant_start`. A new
pure function in the format package, `just_dna_format.sv_extents.sv_call_verdict(start, allele, call, extent=None, *,
chrom=None)`, answers whether one sample call is that allele: true, false or unknown, with a reason; `sv_call_matches`
returns the answer alone and `sv_any_call_matches` combines several calls by Kleene's "or". The default for deletions is
reciprocal overlap: 0.7 matches, 0.5 to 0.7 is unknown (measured on 1,802 published extents, where truvari's defaults
accepted 7 % and 0.7 accepted 65 %). Duplications and inversions take the same numbers unmeasured; insertions take
truvari's (500 bases, size similarity 0.7), not measured here. A covering call the row counts (`contained_counts`) is a
match at any overlap. A call with no length, a `CNV` or breakend call, or `DUP` against `INS` is unknown, and so, with no
stated range, is an answer only the call's `CIPOS`/`CIEND` reach. The model refuses a non-symbolic or lengthless allele, a half-stated or inverted range, a
range leaving out the row's own value, and a row stating nothing beyond its key, in `validate` as in `compile`. Against
the variant rows, both commands refuse an extent named by rsID whose start range holds no start of its variant
(`sv_extent_start_outside_range`) or whose lone `start`, stated without `chrom`, is no start of it
(`sv_extent_start_contradicts_variant`, added 2026-12-25 on the pm's ruling; a lone `start` that agrees is valid), or whose
lone `chrom`, stated without `start`, is no chromosome of it (`sv_extent_chrom_contradicts_variant`, the pm's ruling of the
same day). A new
warning code, `sv_extent_describes_nothing`, flags an extent no `variants.csv` row carries. A module without the table
keeps both digests.

## 2026-12-24 — RM687: a study's `breed` (a minor, for 0.15)

`studies.csv` takes an optional `breed` column (S269): the breed(s) a non-human study's animals were drawn from, free
text, several in one cell. The cell splits on `;` or `|` and never on a comma, because 15,336 of the 19,977 names in
the Vertebrate Breed Ontology hold one ("Broholmeren, Denmark (Dog)"); `ancestry` and the other multi-valued cells keep
the shared `,;|`. Authored order is kept, blanks drop, an exact repeat is stated once. `studies.parquet` carries it as a
list column only when a row states one, reverse writes it `|`-joined, and `content_signature` takes it only when
stated, so every existing module keeps its bytes: all 26 reference examples compile to the same files and digests as
before. A breed on a module that is human, by its stated `species` or else by its `genome_build`, draws the new
warning `breed_on_human_module` in both modes; an unknown build with no species withholds it. **A 0.14 reader refuses a
manifest carrying that code, and a `studies.csv` stating `breed`.** Upgrade format first. Built on a branch off 0.14,
placed in 0.15 by D39.

## 2026-12-27 — `v0.14.4`: format, compiler, enricher 0.14.4 (a patch, on `main`)

**Cut on 2026-12-27** on `cut/0.14.4` off `main`, merged at `7d41e73b`, **published** to PyPI on 2026-12-27 (the
lead, under D3), tag `v0.14.4`; the six files' SHA-256 match PyPI's. All three packages, for three items since 0.14.3. RM729 gives the
enricher's `draft_rows.csv` its own info line in `validate` and `compile`; RM730 lets an authored `<DEL:n>` with its
rsID read `same_event` against the rsID's spelled-out deletion, so `compile --strict` keeps it; RM732 part 1 states what
an empty `score_references.csv` `ancestry` means.

- **Versions and floors (one number per cut):** format 0.14.4, compiler 0.14.4, enricher 0.14.4; floors compiler `just-dna-format>=0.14.4`, enricher `just-dna-format>=0.14.4`, enricher `just-dna-compiler>=0.14.4`, enricher `just-dna-compiler[compat]>=0.14.4`. No third-party floor moved. PyPI's latest at the cut: format 0.14.2, compiler 0.14.2, enricher 0.14.3.
- **Old-reader breaks:** none. No closed vocabulary gained a member, and no public name was added or retyped.
- **The release record** (`RELEASE_RECORDS["0.14.4"]`): a measured zero against 0.14.2, the newest published
  compiler. 28 reference modules compiled under both from one spec root moved on no axis (content_signature,
  manifest_fields, parquet_bytes, parquet_schema, warnings: 0/28 each); RM729's info line is read by none of them.
- **The derivation record** (`DERIVATION_RECORDS["0.14.4"]`): corrects `resolution.csv` for RM730, so
  `needs_rederive("0.14.3", "0.14.4", "resolution.csv")` is `True`: `enrich --rederive` refreshes an `undecided`
  verdict 0.14.3 wrote for an authored `<DEL:n>`. RM729 and RM732 part 1 move no derived table.
- **Known issues:** INTEGRATION_0_14 § 4 stands.
- **Residuals:** RM747 (RM730's: a recorded `same_event` does not bind the ALT). RM729 closes with none. RM732's part
  2 (`multi` for a pooled cohort) stays open, placed in 0.16.
- **Gates at the cut:** the full suite on the cut branch at 21b41632 (14687 passed, 175 skipped; the two tests
  reading this then-unfilled line deselected as known red, and green on the commit that fills it; one red,
  `test_every_residual_is_homed`, read RM729's `**Residuals** none.` with its full stop as an unhomed residual, fixed
  in the same commit and green); ruff, ruff format, the key type gate, mypy (230 files) and the strict docs build green,
  run by hand after the suite's red; the 32 cache-lane gates and CI (`ci.yml`) green at `7d41e73b`, the ruff job on a
  rerun after the Atlas proto fetch at install time answered 503. The enricher wheel carries the same file list as 0.14.3.

## 2026-12-26 — RM729: validate and compile name the enricher's draft record separately (a patch, for 0.14.4)

`validate` and `compile` now report `draft_rows.csv` on its own info line, whether it sits at the
spec root or under `derived/`. The count on `Files not carried into the artifact and not uploaded`
covers only the remaining files. The draft record stays local as before.

## 2026-12-26 — RM730: a symbolic deletion keeps its rsID through strict compilation (a patch, for 0.14.4)

The enricher now records `same_event` in `resolution.csv` when an authored `<DEL:n>` and the
rsID's spelled-out deletion agree on length, position and anchor base. A reference read can also
confirm another anchor in a repeat. A missing or different length at the same anchor still reads
`undecided`. Run `enrich --rederive` to refresh an earlier verdict. The authored token survives
the round trip.

## 2026-12-26 — RM732, part 1: an empty `score_references.csv` `ancestry` has a stated meaning (a patch, for 0.14.4)

An empty `ancestry` on a `score_references.csv` row now means, in the field's description, TABLES.md and SCHEMAS.md,
that the reference population is not stated as one superpopulation. A pooled, multi-ancestry cohort and an unstated
one read alike, and nothing in the row tells them apart; `cohort` names the population. A reader must not take an
empty cell as matching any sample's ancestry. No validation changes. Telling a pooled cohort from an unstated one
(`multi`, from `pgs.VALID_TRAINING_ANCESTRY`) is RM732's part 2, placed in 0.16.

## 2026-12-26 — `v0.14.3`: enricher 0.14.3 (a patch, on `main`)

**Cut on 2026-12-26** on `cut/0.14.3` off `main`, merged at `d7e6b036`, **published** to PyPI on 2026-12-26 (the
lead, under D3), tag `v0.14.3`; the two files' SHA-256 match PyPI's. The enricher alone, for three items since 0.14.2. RM725 lets
`clinpgx check` match a single multi-base allele on `MT` and on `Y` outside the PARs; RM726 generates the Atlas type
stubs with `mypy-protobuf`; S280 silences a polars warning in the GWAS Catalog builder.

- **Versions and floors (one number per cut):** format 0.14.2, compiler 0.14.2, enricher 0.14.3; floors compiler `just-dna-format>=0.14.2`, enricher `just-dna-format>=0.14.2`, enricher `just-dna-compiler>=0.14.2`, enricher `just-dna-compiler[compat]>=0.14.2`. No runtime third-party floor moved; the enricher's build requirements gain `mypy-protobuf>=5.1.0` (RM726), which only a build from the sdist reads. PyPI's latest at the cut is 0.14.2 for all three.
- **Old-reader breaks:** none. No closed vocabulary gained a member, and no public name was added or retyped.
- **The release record** (`RELEASE_RECORDS["0.14.3"]`): none is written. The compiler did not move, so nothing
  compiles differently, and format and compiler stay at 0.14.2.
- **The derivation record** (`DERIVATION_RECORDS["0.14.3"]`): examined, and empty. `needs_rederive("0.14.2",
  "0.14.3", table)` is `False` for every table: RM725 changes only what `clinpgx check` records in `verification.json`,
  RM726 how the type stubs are built, and S280 a warning.
- **Known issues:** INTEGRATION_0_14 § 4 stands; RM725 closes the allele 0.14.2 named as left unmatched.
- **Residuals:** none. RM725's and RM726's entries each close with none.
- **Gates at the cut:** the full suite on the cut branch at 1ea89961 (14671 passed, 175 skipped; the two tests
  reading this then-unfilled line red: one deselected as known, the other failing in the run, both green on the
  commit that fills it); ruff, ruff format, the key type gate, mypy (230 files) and the strict docs build green, run
  by hand after the suite's red; the 32 cache-lane gates and CI (`ci.yml`) green at `d7e6b036`; the runtime
  requirements equal 0.14.2's. The enricher wheel and sdist carry the same file list
  as 0.14.2; the generated `_pb2.py` modules are byte-identical and only their `.pyi` stubs changed (RM726).

## 2026-12-26 — RM725: ClinPGx matches single multi-base alleles at haploid loci (a patch, for 0.14.3)

`clinpgx check` now reads an unseparated nucleotide call as one allele on `MT` and at a `Y`
position known to lie outside both pseudoautosomal regions. That includes `CCCCCCC` at
MT-RNR1 `rs1556422499`, which 0.14.2 left unmatched. Elsewhere, including `X` and rows
without a resolved locus, the check still reads `CT` as `C/T` and leaves longer calls unsplit
and unmatched. Rerun the check to refresh the comparison. No authored table changes.

## 2026-12-26 — RM726: Atlas stub generation handles nested RPC messages (a patch, for 0.14.3)

`atlas generate` and the enricher wheel build use `mypy-protobuf` for both message and service
stubs. A nested RPC response used to stop the local generator with a `KeyError`. Strict mypy
now checks the generated types directly, without a rewrite of the message annotations. The
`[atlas]` runtime dependencies and the requests on the wire are unchanged.

## 2026-12-26 — S280: the GWAS Catalog builder no longer warns under polars 1.x (a patch, for 0.14.3)

`gwas_catalog_build._ancestry` passes `empty_as_null=True` to its `explode`, as `_associations` already did, so a
build on polars 1.x no longer prints polars' `empty_as_null` DeprecationWarning (just-module-creator's report, S280).
No output moves: a category cell that splits into no group gives its study none under either polars default, and a
test pins that.

## 2026-12-25 — `v0.14.2`: format, compiler, enricher 0.14.2 (a patch, on `main`)

**Cut on 2026-12-25** on `cut/0.14.2` off `main`, merged at `00ebe0a9`, **published** to PyPI on 2026-12-25 (the lead,
under D3), tag `v0.14.2`; the six files' SHA-256 match PyPI's. Five items since 0.14.1: RM643, RM712 and RM720 correct the
enricher's placement key, ClinPGx genotype match and `mitomap miss` wording; RM644 types the Atlas client from generated
stubs; RM681 (S265) adds two reference examples for score readers, with the compiler fix one of them found. Format
moves only because the release record it carries gained this release's entry.

- **Versions and floors (one number per cut):** format 0.14.2, compiler 0.14.2, enricher 0.14.2; floors compiler `just-dna-format>=0.14.2`, enricher `just-dna-format>=0.14.2`, enricher `just-dna-compiler>=0.14.2`, enricher `just-dna-compiler[compat]>=0.14.2`. Third-party floors and PyPI's latest at the cut: no third-party floor moved. PyPI's latest at the cut is 0.14.1 for all three.
- **Old-reader breaks:** none. No closed vocabulary gained a member and no public name is new.
- **The release record** (`RELEASE_RECORDS["0.14.2"]`): a measured zero, 28 reference modules compiled under 0.14.1 and
  0.14.2, no axis moved in any. RM681's withholding acts only where `compile` already refuses.
- **The derivation record** (`DERIVATION_RECORDS["0.14.2"]`): one correction, `resolution.csv` (RM643), so
  `needs_rederive("0.14.1", "0.14.2", "resolution.csv")` is `True` and every other table `False`.
- **Known issues:** INTEGRATION_0_14 § 4 stands; none is fixed here.
- **Residuals:** RM725 (RM712's: a single multi-base haploid allele left unmatched) and RM726 (RM644's: the
  local service-stub generator). RM681's defect was fixed in its landing.
- **Gates at the cut:** the full suite on the cut branch at 261972e3 (14653 passed, 175 skipped; the two tests
  reading this then-unfilled line deselected as known red, and green on the commit that fills it); the release sweep's
  gate; ruff, ruff format, mypy, the key type gate and the strict docs build green.

## 2026-12-25 — RM681: readers can test a bound score override and a score distribution (a patch, for 0.14.2)

Two [reference examples](REFERENCE_EXAMPLES.md#15-a-published-prediction-model) compile offline.
`metaprs_cad_override` replaces one PGS002262 coefficient and sets `catalog_identical` to false.
`rs334_dosage` supplies a mean, SD and quantiles in `score_references.parquet`. Consumers can
pin the spec directories and compiler to the same release and compile them in their tests.
The second example found a defect, fixed here: when a `model_terms.csv` row is refused, `validate`
no longer also warns that a `meta.csv` selector naming its model matches nothing.

## 2026-12-25 — RM644: mypy checks the Atlas client against the pinned RPCs (a patch, for 0.14.2)

`atlas generate` and the wheel build now generate type stubs alongside the Python bindings.
A renamed response field or a request sent to the wrong RPC now fails the type check. The
client no longer keeps its own copy of the message definitions or checks for bindings at each
call. The `[atlas]` extra and the requests sent on the wire are unchanged.

## 2026-12-25 — RM643: placement verdicts distinguish missing cells from stated values (a patch, for 0.14.2)

After the hosting filter, the enricher used to look up a missing position as VCF position zero
and a missing chromosome or allele as the text `None`. Either could pick up another locus's
verdict. The lookup now keeps missing cells empty and folds chromosome aliases and allele case.
A second spelling of a disputed locus can no longer escape withholding. Only the internal key
changes. The columns of `resolution.csv` stay the same.

## 2026-12-25 — RM712: ClinPGx compares whole alleles when checking evidence levels (a patch, for 0.14.2)

The direct genotype check used to sort every base together. That let `CTC/TTT` take the level
published for `CTT/CTT` without a warning. The check now sorts the two alleles intact. ClinPGx's
`CT` still matches `C/T`. Longer concatenations give no direct match and the existing warning
counts unanswered rows, including the single `CCCCCCC` allele at MT-RNR1 `rs1556422499`.
Rerun `clinpgx check` to refresh an earlier comparison. The authored
table and the separate fallback for cited deletions are unchanged.

## 2026-12-25 — RM720: `mitomap miss` explains rated indel misses after left-alignment (a patch, for 0.14.2)

Since 0.7.3 the join has left-aligned indels from both MITOMAP and ClinVar against rCRS.
The warning now explains that a missed indel may be absent from the ClinVar snapshot or
spelled in a way that left-alignment cannot reconcile. `mitomap draft`'s note on such a lane said the same
rows were absent "under any spelling"; it now says the same two readings. The join and its counts are unchanged.

## 2026-12-25 — `v0.14.1`: format, compiler, enricher 0.14.1 (a patch, on `main`)

**Cut on 2026-12-25** on `cut/0.14.1` off `main`, merged at `e3c083e9`, **published** to PyPI on 2026-12-25 (the lead,
under D3), tag `v0.14.1`; the six files' SHA-256 match PyPI's. One item since 0.14.0: RM678 (S261), `validate` and `compile` name the
spec files that are neither read nor carried into the artifact. Format moves only because the release record it carries
gained this release's entry, and the enricher only to carry the compiler floor.

- **Versions and floors (one number per cut):** format 0.14.1, compiler 0.14.1, enricher 0.14.1; floors compiler `just-dna-format>=0.14.1`, enricher `just-dna-format>=0.14.1`, enricher `just-dna-compiler>=0.14.1`, enricher `just-dna-compiler[compat]>=0.14.1`. Third-party floors and PyPI's latest at the cut: no third-party floor moved. PyPI's latest at the cut is 0.14.0 for all three.
- **Old-reader breaks:** none. No closed vocabulary gained a member and no public name is new.
- **The release record** (`RELEASE_RECORDS["0.14.1"]`): a measured zero, 26 reference modules compiled under 0.14.0 and
  0.14.1, no axis moved in any. RM678's line is info, never a warning, and reaches no manifest field.
- **The derivation record** (`DERIVATION_RECORDS["0.14.1"]`): empty. The enricher's code did not change, so
  `needs_rederive("0.14.0", "0.14.1", table)` is `False` for every table.
- **Known issues:** INTEGRATION_0_14 § 4 stands, with RM700 added after 0.14.0 was published; none is fixed here.
- **Residuals:** none from RM678. RM681 (two reference examples, placed in 0.14.1 if built by then) was not built
  before the cut and goes to the next patch.
- **Gates at the cut:** the full suite on the cut branch at 5bf8e0ec (14555 passed, 175 skipped; the two tests
  reading this then-unfilled line deselected as known red, and green on the commit that fills it); the release sweep's
  gate; ruff, ruff format, mypy, the key type gate and the strict docs build green.

## 2026-12-24 — RM678: validate and compile report files that stay behind (a patch, for 0.14.1)

A spec with an extra table such as `heritability.csv` passed both commands without telling the author
that the registry would never serve it (S261). `validate` now prints one info line and `compile` logs it
at INFO, naming every file directly in the spec root or `derived/` that is neither read nor carried
(hidden files left out): `Files not carried into the artifact and not uploaded (2): heritability.csv,
notes.md`. The `compile` command itself prints no INFO line (nor the shipped-log one beside it), so at a terminal the
line is read from `validate`. The files still stay local, as S16 has it; warnings, the manifest and every digest are
unchanged.

## 2026-12-25 — `v0.14.0`: format, compiler, enricher 0.14.0 (a minor, the `0.14` branch)

**Cut on 2026-12-25** from `cut/0.14.0` (the `0.14` branch at 9916efc4 with `main` merged in). An even minor (features
and the maintainer's decisions): its row's 41 items, after one review round (D39, below), and the consumers' early preview
(PREVIEW_0_14, D34), sent at 99eb40de while seven features were unbuilt; INTEGRATION_0_14 § 5 names what changed since.
Published to PyPI on 2026-12-25 by the lead under D32, once the cut's audit passed at 9ae82b1f; tagged `v0.14.0` on the
merge commit 55c22f85.

- **Versions and floors (one number per cut):** format 0.14.0, compiler 0.14.0, enricher 0.14.0; floors compiler `just-dna-format>=0.14.0`, enricher `just-dna-format>=0.14.0`, enricher `just-dna-compiler>=0.14.0`, enricher `just-dna-compiler[compat]>=0.14.0`. Third-party floors and PyPI's latest at the cut: no runtime third-party floor moved; the enricher gains an optional `supplements` extra (`openpyxl>=3.1.5`, `pypdf>=7.4.2`) for RM496's supplement search. PyPI's latest at the cut is 0.13.1 for all three.
- **Old-reader breaks: raise the format floor first.** New closed members (INTEGRATION_0_14 § 1): the warning codes
  `meta_count_unreachable`, `unplaced_mirrored_genotype`, `unknown_genome_build`, `missing_species` and
  `missing_genome_build`; phase `trans`; `quote_source=supplement`; the diplotype ambiguity kinds `phase`, `identical`
  and `open`; the four species sources; and 34 contigs `VariantRow.chrom` now accepts on their own builds (`23`-`38` on dog,
  cattle and horse builds, cat `A1`-`F2`). `VerificationRecord.missing_ref_count` is new under `extra="forbid"` and
  written only on a `reference_allele` record that counts one, so a 0.13 reader refuses such a record; a 0.13 `MetaRow` refuses the rule columns and `call_floor`; a 0.13 spec
  reader refuses `species` and `species_name` and a 0.13 manifest reader drops them. A human module compiled by 0.14
  without `species: 9606` carries `missing_species`, which a 0.13 reader refuses.
- **The release record** (`RELEASE_RECORDS["0.14.0"]`): measured against published 0.13.1 over v0.13.1's 24
  reference modules (0.13.1 refuses every current spec's `species`, so the tag's specs are the spec root on both sides).
  `manifest_fields` moved on 24 (RM594's `diplotype_pairs` and RM266's `diplotype_ambiguities` on the six modules with
  `diplotypes.csv`, RM609's null `gwas_summary_stats` on all), warnings on 24 (RM652's `missing_species`, and
  `missing_genome_build` on pathogenic_clinvar); `content_signature`, `parquet_schema` and `parquet_bytes` on none.
- **The derivation record** (`DERIVATION_RECORDS["0.14.0"]`): one correction, `gwas_effects.csv` (RM607: a multi-trait
  association's traits sorted by EFO id, which can move `gwas_effect_signature`). RM496's supplement search is a fill:
  0.13 left a body miss of an article with supplements unsettled, so no recorded count is wrong. The record's comment
  names every other item and why it corrects no derived row.
- **Reviews:** one round (D39, five reports, on 3553ff68). Five rulings before the cut: C1, a blocker (a contig filled
  from `resolution.csv` is refused only when another build names it, so two real GRCh38 modules compile as under 0.13.1),
  F1 (RM666's refusal of a contig an animal build lacks, declared with its table), S1 (a human-only pass warns once on an
  animal build with no species), F2 (`GwasSummaryStatRow` normalizes its rsID and refuses two equal alleles) and the
  `gwas_catalog` lane's repository name. The other fifteen classes are 0.15 items, RM695 to RM709.
- **Known issues** (INTEGRATION_0_14 § 4): the `gtex_eqtl` lane's inferred size (RM555); a mirrored indel can match one
  summary-statistics line both ways (RM695); a recorded `resolution.csv` row counts as placed whatever its build (RM699);
  a ClinPGx check can pass a genotype the deletion cannot produce (RM703); `draft-gwas --include-flank` writes the nearest
  gene into `gene` (RM704); an animal module that states no species gets human facts from the gene-symbol passes (S1,
  RM706); an unplaced carrier can pass strict compilation (RM673) and the witness verdict covers the whole locus (RM674);
  a `diplotype_ambiguities` group can join pairs that differ only in `conclusion` (C2, RM708).
- **Residuals:** each shipped item's, in ROADMAP_HISTORY § The 0.14 minor; RM683 part 2 and RM653 parts 1 and 3 stay
  open for 0.16.
- **Gates at the cut:** the full suite on 8db443fe (14540 passed, 175 skipped; three red: the two tests that read
  this unfilled line, run green after it was filled, and the pinned-text walk, which read only a module logger named
  `logger` and missed S1's warning on pass_species' private `_logger`, fixed in 2f17972c and its file rerun green, 598
  passed); ruff (check and format), the key type gate, strict mypy (0 errors over 230 files) and the strict docs build
  green on 2f17972c; the release sweep's gate covers the measurement (run on v0.13.1's 24 specs both sides, since
  published 0.13.1 refuses every current example's `species`); the batch of earlier failures green before the suite
  (D40); the review round's five fixes each tested on their own and in full run 5; both new lanes published
  (`just-dna-seq/gtex_eqtl`, `just-dna-seq/gwas_catalog`). The cache-lane gates and CI (`ci.yml`) passed at the merge
  commit on `main`, 55c22f85: CI run 51763879764, green after one rerun of the docs-site job, which had failed on a
  GitHub 503 fetching an AlphaGenome proto.

## 2026-12-24 — RM266 reads RM669's open positions: the `open` kind is filled (a minor, for 0.14)

`compilation.diplotype_ambiguities` now reads `haplotype_open_positions.csv`. A module with open
positions gets `open` groups and their warning sentence under `diplotype_phase_ambiguous`, and the
pairs naming an open haplotype leave `phase` and `identical`. `validate` and `compile` read the same
filled rows, leaving out a refused row, so both publish the same sentences. An open row is placed on a
haplotype's site when the two share an rsID or a coordinate, the rule `OpenSite.names` states, and the
haplotype is found by RM669's keys (name case-folded, gene compared as a gene). A pre-flight whose open
table did not load whole publishes no phase sentence, as it already did for `haplotypes.csv`.
`table_checks.OpenSite` gains `ref`, the row's reference base, when stated or filled. A module without
the table publishes what it did before. On CYP2D6 drafted offline from the CPIC snapshot, with its
`resolution.csv` filled, the field lists 243 `identical`, 15 `phase` and 228 `open` groups (662 pairs),
`open_complete` true; CYP2C19 lists 6 `open` groups.

## 2026-12-24 — RM685: a declined `enrich` run asks no human-only source (a minor, for 0.14)

A module stating a non-human species and binding a PGS score had `enrich` ask the PGS Catalog for the score's terms and
then report every source declined for that species: the Catalog step ran before the species decline returned. It now
runs only after the run's species decision lets it through, so a declined run sends the Catalog and its Hub mirror
nothing, and reads neither `pgs.csv` nor `catalog_score_terms.csv`. The one source such a run may still ask is the
module's own Ensembl species (RM683). On an allowed run an invalid `resolution.csv` now refuses before the Catalog is
asked rather than after. No field, no printed line and no manifest change.

## 2026-12-24 — The species block's proof module: FGF5 long hair in the dog (a minor, for 0.14)

`reference_examples/fgf5_dog_long_hair/` is a dog module (`species: 9615`, `genome_build:
ROS_Cfam_1.0`) with one real variant above chromosome 22: FGF5 Cys95Phe, `rs851828354` at
32:4533621 G>T, the long-haired genotype `T/T`, citing Housley and Venta 2006 and Cadieu 2009
(PROPOSAL_0_14 § 12, D31). It compiles under `--strict` without a `resolution.csv`, and
`compile → reverse → compile` holds `artifact.digest` and `content_signature`.
`module_species` reads 9615 as stated. Every human-only enricher pass refuses it and writes
nothing, `enrich` declines its human links, and `literature`, the one pass not gated on
species, accepts it.
`compiler/tests/test_fgf5_dog_example.py` and `enricher/tests/test_fgf5_dog_example_refusals.py`
hold this. The refusal sweep's roster comes from `PASS_SPECIES`, not a hand list. Two
corpus tests no longer assume every example is human: each example's `species` must now be
its assembly's taxon.

## 2026-12-24 — RM679: species checks and warnings follow the stated taxon (a minor, for 0.14)

A known scientific name must agree with the stated taxon: `spelling.SPECIES_NAMES` lists each
assembly taxon's scientific name and its NCBI synonyms (`Canis familiaris` for dog, `Felis
silvestris catus` for cat), checked against NCBI Taxonomy. An unfamiliar name still passes the
spelling check. A dog module refused for its label, or missing its assembly, now gets one error
instead of one per row on a dog chromosome; the second lists the known dog builds. For a stated
non-human species the compiler and `load_spec_variants` drop the human ancestry and GRCh38
publishing advice. The coordinate warning counts every coordinate-keyed row, including rows that
already had coordinate keys, so a human GRCh37 module with an indel may report a higher count.

The assembly table links `T2T-CHM13v2.0` to `T2T-CHM13` and preserves both spellings for
content identity. Registry cards can use `manifest.species_from_fields` to get the same
answer as `module_species` without constructing a manifest.

## 2026-12-24 — RM684: the `fully_resolved` line says why it is true after a species decline (a minor, for 0.14)

On a dog module whose author stated every position, `enrich` declined its human sources and
printed `fully_resolved: True`, which read as though the sources had answered. The flag keeps
its value; the line now says what it rests on and which species the sources were declined for:
`rows: 0  fully_resolved: True (nothing needed resolving: no subject lacked an authored position;
sources declined for species 9615)  sources: []`, or `fully_resolved: False (left unresolved:
sources declined for species 9615)` when a subject has no position. With an earlier
`resolution.csv` row kept the words are `no subject lacked an authored or recorded position`. A
run the species gate allowed prints the flag bare. `just-dna-compiler compile` appends `, every position
authored, so nothing needed resolving` inside the `(over N variant row(s))` parenthesis when no
resolution table and no `--ensembl-cache` filled a position. No field and no manifest change; a
script grepping `fully_resolved: True` or `(over N variant row(s)` still matches.

## 2026-12-24 — RM266: the diplotype pairs an unphased file cannot tell apart, as data (a minor, for 0.14)

`compilation.diplotype_ambiguities` lists, per gene, every group of diplotype pairs whose rows
disagree and that an unphased genotype cannot separate: `phase` (phase settles it), `identical`
(nothing does) and `open` (a haplotype with open positions fits another pair, so phase may not).
Before this the groups reached the artifact only as the warnings' three examples. Each list is
whole, and each gene's group count per kind equals the count its warning states, because both are
written from one computation. The `open` kind is ready for RM669's open positions and stays empty
until that table is loaded: those pairs leave the other two kinds, at most 5,000 pairs are listed
for one gene, and over that `open_complete` is false and none is listed. Its warning is a new
sentence under the existing `diplotype_phase_ambiguous`. Without open positions every warning
reads as before. The field is derived, so `reverse` writes none of it and the recompile
re-derives it.

## 2026-12-24 — RM677: the enricher tests catch private compiler modules and attributes (a minor, for 0.14)

The import guard now catches `positional._unplaced_mirrored_genotypes` even when the enricher
imports `positional` under another name or assigns it to one, and it catches a write or delete
of a compiler private as well as a read. It also checks each segment of the compiler module
path in both `import` and `from … import`. The enricher already calls the public function, so
the guard finds nothing today. Tests only.

## 2026-12-24 — RM671: preprint PDF supplements are read, and a slow archive stops at a time limit (a minor, for 0.14)

Europe PMC's preprint repository refuses every PDF asked for by name (`type=FILE`) with a 403, so the supplement
search left each preprint's PDF supplement unread as `could not fetch`. It now reads a preprint supplement from the
address the file listing gives for it, when that address is https on a Europe PMC host. It asks by name when that
address redirects or refuses. A supplement download also has a wall-clock limit, its retries included
(`EuropePmcClient.supplement_seconds`, 300 s by default). Past it the file is reported unread as `time limit`. A read
may wait up to 120 s, because the archive route can take a minute to send its first byte. Two opt-in network tests (`JUST_DNA_NETWORK_TESTS=1`) check both routes against
PMC10638443 and PPR1355706. Both passed live in each of five runs on 2026-12-24, taking 1.3 to 4.4 minutes.

## 2026-12-24 — RM609: a pass fills each named study's summary statistics, nulls included (a minor, for 0.14)

`just-dna-enricher gwas-summary-stats SPEC --study GCST…` writes `gwas_summary_stats.csv`: each named
study's harmonised test of each module variant, a null result included. A study with a tabix index is
read by byte ranges (GCST90448601: a 1.4 MB index and one 64 KB block per variant, against a 166 MB
file), and one without is streamed, filtered and never kept, refused over `--max-stream-mb` (1,000 MB)
before its first byte. Rows match by GRCh38 position from `resolution.csv` and the unordered allele pair,
and keep the file's orientation and `hm_code`. The legacy layout is read from its `hm_*` columns. Each
study that gives a row gets its own licence row, `gwas_catalog:<accession>` at the `gwas_effect` layer,
from the live study record's `terms_of_license`; a record that cannot be read withholds the study. The
pass is human and GRCh38 only. `producers.TABLES_AWAITING_A_PRODUCER` is now empty, and
`licensing.record_table_sources` takes `source_terms`. A row's `rsid` is stored lower-cased and refused
when it is no rsID, and a row naming one allele as both effect and other is refused; the pass counts
such a study line under `withheld` (`rsid`, `equal alleles`) and writes the rest.

## 2026-12-24 — RM683 part 1: an animal's rsIDs are placed through Ensembl's own species (a minor, for 0.14)

A dog module's `enrich` declined every link and placed nothing. Where Ensembl serves the module's
species on the module's own assembly (ROS_Cfam_1.0, F.catus_Fca126_mat1.0, ARS-UCD2.0, EquCab3.0,
GRCm39 as probed today), `enrich` now asks `/variation/<species>/` for each rsID-only subject. It writes
the placement under `source=ensembl-rest`, `authority=ensembl` and the module's build, plus the Ensembl
licence row. The served assembly is asked on every run, and an older build such as CanFam3.1 is declined
by name with nothing lifted. `--offline` reports the rsIDs as nobody-asked. An unreachable rsID, a record
mapped on another assembly and an unreadable indel anchor each get no row and their own warning.
`EnrichmentResult.species_link` says which of these happened. The compiler's fill is still GRCh38-bound,
so it does not yet apply these rows. OMIA, EVA's files, MGI and Animal QTLdb are 0.16.

## 2026-12-24 — RM607: `gwas --offline` answers from one dated GWAS Catalog release (a minor, for 0.14)

`gwas --offline` used to ask nobody. It now reads the new `gwas_catalog` lane, built by
`gwas-catalog-build` or fetched by `cache pull --only gwas_catalog`, and writes the same rows the
REST API gives for that release, each `dataset` naming it (`gwas_catalog_2026-11-19`). An rsID the
lane holds nothing for gets `not_found` at that release. With no lane, or one that cannot answer, the
pass writes nothing and says which (`GwasResult.skipped_reason`). Without `--offline` the pass asks the
live Catalog exactly as before and never reads the lane, because the lane is weeks behind it.

The lane takes three files from one EBI release folder: the experimental associations parquet (the
only file carrying `association_id`), the ancestry TSV and the genomic contexts, reduced to Ensembl's
reading of whether a variant lies inside a gene. The builder takes the newest folder that has the
parquet; on 2026-12-24 that is 2026-11-19, since 2026-12-08 has none. The reader is
`gwas_catalog.open_gwas_catalog`, and `enrich_gwas(rsids=…)` asks named rsIDs instead of the module's,
for RM608's drafter. EBI ships no licence file, so the lane carries a `LICENSE.txt` with its terms'
notice, attribution and URL, pinned by `release.json`'s `license_sha256`.

**Corrected derivation.** Both routes now sort a multi-trait association's `trait_efo_id` and `trait`
by EFO id, the label kept with its id. This can move `gwas_effect_signature` for a table with
multi-trait rows. A merge keeps existing rows: delete `gwas_effects.csv`, re-run and recompile to
adopt it.

## 2026-12-24 — RM608: start a module from a gene or a trait (a minor, for 0.14)

`just-dna-enricher draft-gwas spec/ --gene APOE` (or `--trait EFO_0004611`) reads the offline GWAS
Catalog lane and appends one `variants.csv` stub per rsID it draws: `rsid` and `gene`, with the
placeholder in `genotype`, `state` and `conclusion`, so the module does not compile until a person
writes them. It then runs the `gwas` pass over those rsIDs, which stays the only writer of
`gwas_effects.csv`. `--gene` reads variants inside the gene by Ensembl's mapping; `--include-flank`
adds intergenic variants whose closest gene it is. `--trait` matches the exact ontology id, without
children. Haplotype and interaction associations, and associations with no rsID link, draft nothing
and are counted. `--max-p` filters associations before variants are counted, and `--max-variants`
(200) refuses with the count before anything is written. The `gwas` pass gains `rsids=`, an explicit
subject list that reads no authored table, because a stub's placeholder makes the module-wide read
refuse. The lane is RM607's, read through RM607's reader only (`gwas_catalog`, which gains
`read_rsid_contexts`, `read_association_links` and `read_trait_association_links`), and the pass runs
offline over the same lane directory (`enrich_gwas(gwas_catalog_cache=…)`), so a drafted module's
`gwas_effects.csv` holds the rows `gwas --offline` writes and the run makes no request.

## 2026-12-24 — RM555: a consumer can ask which gene's expression a variant moves, per tissue, or learn it was tested and moves none (a minor, for 0.14)

The enricher has a `gtex_eqtl` lane built from GTEx release 8. `gtex_eqtl.lookup_eqtl` takes one placed
GRCh38 allele, optionally a gene and a tissue, and answers `significant` (the significant pairs, each slope
on GTEx's alternate allele, which the answer names), `tested_null` (tested in reach of a gene, nothing
significant) or `untested`. With no gene or tissue named it returns the significant rows and the number of
tested pairs, never a row per null. A lane that cannot be read raises `GtexEqtlReferenceError` rather than
answering `untested`. The build reproduces GTEx's own `num_var` for every gene and tissue before it writes,
and refuses otherwise. GTEx states no named licence: commercial use is unknown and warns, and the snapshot
carries the required acknowledgement and the notice that v8 is not GTEx's most current data. The lane is
not yet published; the whole build and the upload are the lead's, after the pm's sign-off.

## 2026-12-24 — RM378: every error carries a code, and `errors_summary` counts them (a minor, for 0.14)

`ValidationResult`, `CompilationResult` and `ClosureResult` gain `errors_summary`, `errors` counted by
code: complete, or empty for a caller passing plain strings, never partial. Each error is a
`findings.CodedError` naming a member of the new closed `vocab.VALID_ERROR_CODES`; a warning that
`strict` raises to an error keeps its warning code. The messages are unchanged, and the three refusals
published by phrase (S129, S213) carry the codes their tables name: `unresolved_positions`,
`genome_build_disagreement`, `catalog_terms_missing`. Not in the manifest. The CLI prints
`error codes: …` after the error lines. New: `CodedError`, `CodedRefusal`, `restate_error`,
`error_code`, `classify_errors`, `RETIRED_ERROR_CODES`. The code table is
[COMPILER.md § Error codes](COMPILER.md#error-codes-014-rm378): 65 codes after the pm's read. A contig some
build names and the module's build lacks is `contig_not_in_build` whether authored or filled by
`resolution.csv`, a scaffold only another build names included; an authored contig no build names is `row_rejected`. `species_without_genome_build` and
`haplotype_position_defining_and_open` are published for the sites RM679 and RM669 add. The set is left
out of INTEGRATION_0_14 § 1's table, since no manifest, spec or verification field binds it.

## 2026-12-24 — RM669: a star allele can say "either base fits here" (a minor, for 0.14)

A new optional authored table, `haplotype_open_positions.csv`, lists the positions a named haplotype leaves
open: any base in `allowed`, or no call, fits there, and a base outside it still rules the haplotype out.
CPIC writes such a position as an IUPAC code (CYP2C19 `*2` is `rs4244285 A` plus three positions written
`R`). The drafter used to drop them, and a matcher then read each as the reference base. `draft --gene` now
writes them, decoding the code into its plain bases: 53 positions in 21 haplotypes of five genes on the
cached snapshot, two of them by position because CPIC gives no rsID. The compile fills their positions
from `resolution.csv` like `haplotypes.csv`'s, and `reverse` gives the authored cells back.

`allowed` holds plain bases only, stored sorted (`G,A` is `A,G`); a code letter is refused with the bases it
stands for. The compiler refuses a position that is both defining and open for one haplotype, and warns,
under the existing `star_allele_undefined`, about a haplotype given open positions that `haplotypes.csv`
does not define. A draft withholds an open position the module already defines by one base, and says so.
A module without the table is unchanged, and a consumer that does not read it keeps today's answer while
the module's `haplotypes.csv` keeps its rows. A module that deletes a defining row to take the open row
changes such a consumer's answer, which then reads the reference base there; where it stated either base as
two lines, the consumer rules a carrier of the other one out. Such a module is published once its consumers
read the table (RM694).
`table_checks.open_positions(rows)` is the one accessor for the loaded rows.

## 2026-12-24 — RM667: the species check suggests a spelling for a mistyped key (a minor, for 0.14)

The species check now reports `genome_bild (did you mean genome_build?)`. It suggests the
nearest top-level field within two edits and still refuses the draft. A misplaced module
field such as `name` keeps its `(a module: field)` hint.

## 2026-12-23 — RM667: a misplaced module field tells the author where it belongs (a minor, for 0.14)

When a draft has `name: x` at the top of `module_spec.yaml`, the species check now reports
`name (a module: field)`. It asks the spec model which keys it accepts and shows a non-string
key by its YAML value. A draft with declared keys can still reach the drafter's own build
check. Both `draft` and `draft-panel` report an unreadable build with `DRAFT FAILED`.

## 2026-12-23 — RM667: human sources refuse a module that states another species (a minor, for 0.14)

A dog module could receive human gnomAD constraint scores because both species have a gene
called IGF1. Human-only passes now raise `SpeciesMismatch` before a fetch or write, including
when a local snapshot can answer. The CLI names the taxon, pass and source and exits 1.
An unknown top-level key in `module_spec.yaml` (including `specie` or `Species`), a malformed
taxon or broken YAML raises `SpeciesDeclarationError`. The CLI labels this
`UNREADABLE` and a mismatch `REFUSED` across commands. In particular, `civic citations`
checks species before opening the snapshot or reading the build, so a malformed taxon
no longer looks like a build error. `check-acmg` checks even before looking for
`variants.csv`. Hosts can check a
draft with `require_species` and read `EnrichmentResult.declined` to tell when `enrich`
skipped its human links, even if all positions were known. Such a run warns and writes
nothing. Both `enrich` and `enrich-and-compile` report that resolution stayed unchanged.
Citation lookup with `literature` still runs. For every module, including human ones,
`enrich` now prints the unresolved total and a capped list of examples, as in
`unresolved: 2 (rs2152382691, rs332)`.
A module whose `genome_build` is an animal assembly but which states no species is still not refused:
each human-only pass warns once that what it writes is human and names the `species:` line to add
(0.14 review S1; a known issue in INTEGRATION_0_14 § 4).



## 2026-12-24 — RM652: a module can state its species and readers recognize legacy human modules (a minor, for 0.14)

Authors can give an NCBI taxon id in `species` and a display label in `species_name`.
Validate and compile refuse an id that disagrees with a known assembly. An unknown spelling
or an omitted species or build warns in both modes. The scaffold and reference examples
state both keys. The manifest and reverse preserve the stated species and label.
Only a stated id other than 9606 enters `content_signature`. Readers ask `manifest.module_species`
for the stated id, the human default for an absent or pre-0.14 compiler stamp, the assembly's
taxon or an unknown answer, in that order.

A dog study on `chr30` now joins the variant on `30`. All tables and coordinate keys use
the same spelling (RM666). Human contig errors again quote each authored cell and its line.
Two alleles on MT warn for any species, and a non-human Y without a pseudoautosomal table
gets an undecidable finding. Unknown builds show every spelling and suggest a case match
first. Species lookup reads pre-releases as their release and quotes malformed stamps in full.

Validate and compile now tell authors to run `close` again if they add `species` to a closed
module. A module published before 0.14 needs no edit because it already reads as human.

`needs_recompile` and `release_version` again refuse a stamp such as `0.14.0rc1`. Only
`module_species` reads it as 0.14.0. The missing species warning limits the advice
about leaving a published module alone to human builds. A shifted CSV row gets one
diagnosis, even when the extra cell looks like an invalid chromosome.

The reference examples were re-verified online: their `artifact.digest` moves on 18 of 25, their
`content_signature` on none, and the same 18 now carry a `dataset_currency` finding that `validate` and `compile` print.

## 2026-12-23 — RM666: variants can name their assembly's chromosomes (a minor, for 0.14)

Dog, cat, cattle, horse and mouse modules accept the contigs recorded for their assembly.
Validate and compile check the same set before writing anything. A dog row on chromosome
30 and a cat row on A1 now round-trip. Human and unknown builds keep the human limit.
A contig `resolution.csv` fills is refused only when another build names it, the authored rule:
a GRCh38 alt or patch locus left by a pre-0.8.1 `resolution.csv` is not refused, as under 0.13.1
(the 0.14 review's C1; the two dogfood modules affected compile to 0.13.1's `artifact.digest`), and a
refused fill names `resolution.csv` and the rsIDs it placed.

## 2026-12-24 — RM663: the phase tests reproduce all 17 answers from the VCF probe (a minor, for 0.14)

The format suite now checks `in_trans` against the [original 17 cases](probes/VCF_PHASING.md#the-17-cases)
under the probe's own names. Each answer agrees with the one written before the probe ran.
The extra reconstructed cases run separately from that comparison. The phase rule is unchanged.

## 2026-12-23 — RM552, RM551 and RM574: materialize bound Catalog scores offline and limit their size (a minor, for 0.14)

`enrich` and `enrich-and-compile` accept a harmonized gzip with `--pgs-file` and check its MD5
when supplied. Replacing stored terms with a file requires `--rederive`. Without a file,
an online refresh re-asks EBI and keeps the previous copy if neither source can answer.
The local `pgs` lane keeps fetched scores by build. Its fallback mirror supplies individual
files and has no lane-wide release. `download=False` still allows EBI to answer and withholds
the Hub mirror. A later online run can recover a missing licence even for a different module.
`ScoreReport.source` names the input and `ScoreReport.source_release` gives its date when known.

`--max-score-terms` refuses a larger score without truncation, including on a cache hit.
Only the frequency pass applies `--max-frequency-terms` to model terms still needing gnomAD
requests. On `enrich-and-compile` it requires `--frequencies`. A resolved Catalog pair
keeps its orientation, so the pass no longer asks gnomAD about the wrong orientation on
a rerun. Both limits default to unlimited.

## 2026-12-23 — RM594: the manifest counts diplotype pairs placeable from the artifact alone (a minor, for 0.14)

For each gene, `compilation.diplotype_pairs` counts distinct pairs and those whose two
haplotypes can be read with the reference bases in the artifact. A caller reading REF
from a VCF can place more. Without `diplotypes.csv` the field is absent. The round-trip
check compares the counts after recompilation, including their absence. The
`reference_allele` record now gives the number of rows lacking a reference base as
`missing_ref_count` (RM592). When every located row lacks one, the count accompanies
`nothing_to_check`. The verification signature covers a reported count, including zero.
Older records keep their signatures.

## 2026-12-23 — RM642: live CPIC recommendations give one gene's activity score as text (a minor, for 0.14)

`CpicClient.recommendations` used to return CPIC's whole score map in
`CpicRecommendation.activity_score`. It now returns the requested gene's score as `str | None`,
just like the snapshot client. Both preserve `≥3.0` and `n/a` and return `None` for a blank or
missing score. Snapshot files and drafted rows are unchanged.

## 2026-12-23 — RM665: a missing Atlas client leaves the expression estimate on the error (a minor, for 0.14)

When no Atlas client is available, `enrich_expression` still raises the same `ExpressionError`
for a plan or a query. Callers can now read the interval, estimated SNVs and seconds, and warnings
from `error.result`. The refused run keeps `planned` false. Other errors carry `result=None`.

## 2026-12-24 — RM672: both Atlas passes reuse the declaration expression records (a minor, for 0.14)

After `alphagenome expression --use non-commercial` writes scores, a second expression run
and `alphagenome check` can use the same declaration without repeating the flag. Both read
the `alphagenome_atlas` row at `expression_effect` first, then a hand-written `annotation`
row if the first states no use. An explicit use still wins. The check writes no licence row.

## 2026-12-24 — RM668: Atlas refinement requires a declared non-commercial use (a minor, for 0.14)

Declare the Atlas use with `declared_use` on `check_variant_impact` or `--use` on
`alphagenome check`. Without a declaration an online check still reports the full local AVI
comparison and warns once if any intervals straddle the threshold. Each such allele stays
`straddles` at the snapshot tier with reason `not_permitted`, matching the verification skip.
A commercial declaration raises `LicenseRefusal` before refinement and the refusal names
the licence file if the check read the declaration there.

## 2026-12-23 — RM658: each scored allele reports its side of a PHRED threshold (a minor, for 0.14)

With a threshold, `check_variant_impact` now returns each scored ALT's side and snapshot interval
in `VariantImpactResult.sides`. An Atlas refinement keeps its PHRED alongside the interval.
An interval that still spans the threshold reads `straddles`. The command prints the answers
in module and ALT order after the usual counts. The attestation is unchanged.

## 2026-12-23 — RM625: CPIC drafts G6PD and CFTR plain names and valid HLA names (a minor, for 0.14)

`draft --gene G6PD` now writes `B (reference)` as `B(reference)` and uses that spelling in
definitions, functions and pairs. Plain names lose only whitespace. The drafter withholds
names that collide within a gene and keeps comma-separated aliases out. Each skip reason
gets one line across the three tables.

On `cpic_snapshot_b0ffd4c6f010`, a re-draft appends `allele_function.csv` rows for HLA-A
(`*31:01`) and HLA-B (`*15:02`, `*57:01`, `*58:01`). Only `gene` and `allele` are filled.
Positive and negative calls still lack a second allele.

For consumers matching warning text, each line now gives nonzero counts followed by
`skipped —`, the reason and a few quoted examples.

| Retired text | What to look for now |
| --- | --- |
| “is not a star-allele string or an HGVS-named allele this drafter can write” | Plain names are written. For skips, match the specific reason, such as `skipped — a comma separates aliases` or `skipped — the model requires IPD-IMGT/HLA nomenclature (RM334)`. |
| “name alleles that are neither star strings nor HGVS names … (legacy or alias names)” | Pairs of writable names are drafted. An alias list gives `skipped — a comma separates aliases, and writing & would claim an HGVS compound`. |
| “carry copy-number notation and were skipped — CPIC writes `x≥3`” | `skipped — copy-number notation (≥) has no defining nucleotide event` |
| “name one allele rather than a pair … haploid gene” | `skipped — one call, not a pair for diplotypes.csv` |

## 2026-12-23 — RM496: the literature pass searches open-access supplements (a minor, for 0.14)

With `just-dna-enricher[supplements]` installed, the literature pass checks quoted passages in
spreadsheets, delimited tables, plain text and PDFs with a text layer. It reports unread files
by article and reason. Citations share one search per article when quotes remain unfound.
Use `--rederive` to repeat a pinned search and `--supplement-max-bytes` to raise the 100 MB
limit on the download and on the combined uncompressed files. Failed attempts cost no allowance.
The limit includes the uncompressed parts inside each workbook. A malformed preprint listing
entry leaves the XML body available. The pass stops requesting preprint files when every
quote matches and keeps `fulltext` if any files remain.
A page without text or a formula without a cached value leaves misses unchecked.
A hit counts wherever it occurs. The new `quote_source=supplement` settles misses after a
complete body and supplement search. Upgrade format readers before writing that value.

## 2026-12-23 — RM609: harmonised GWAS tests compile and reverse (a minor, for 0.14)

A module can carry `gwas_summary_stats.csv` alongside curated associations. Each test retains the
study's allele orientation, harmonisation code and licence link, including when the result is null.
The compiler hashes the facts separately and leaves the curated standard error alone. It refuses
`overrides.csv` entries for these tests because a single update could put the same signed effect on
opposite allele pairs. Supply the table until the study file reader is available.
When a test names a variant missing from the module, the `derived_row_orphan` warning now tells
you to regenerate the table or restore the variant. The table index lists it under “Awaiting an
enricher pass”.

## 2026-12-24 — RM673: unplaced carrier rows at mirrored sites raise a warning (a minor, for 0.14)

When an insertion and deletion exchange the same strings at one position, an unplaced
`pharm_variants.csv` row can match the wrong event. `validate` and `compile` warn in both
modes. The manifest carries `unplaced_mirrored_genotype` once, with separate counts for
the insertion's reference homozygote, the longer-string homozygote, heterozygotes and
single-allele calls. The compiler's `unplaced_mirrored_genotypes` previews the fill.
`EnrichmentResult.unplaced_mirrored` keeps the same coded warning. Strict `enrich`
refuses without writing. Run `enrich` with the witness lanes and `--rederive`. If they
answer `unplaced`, author `chrom`, `start` and `ref` on the affected `pharm_variants.csv`
rows or remove them. The compiler fills `alts`.

## 2026-12-23 — RM533: ClinPGx drafts carrier rows for deletions with known bases (a minor, for 0.14)

`draft-clinpgx --ensembl-cache` uses a unique local GRCh38 deletion when ClinPGx states
the deleted bases. At F508del it adds `A/ATCT` and `A/A` and leaves `CTT/CTT` intact.
Re-drafting changes `content_signature` when it appends rows. A deletion of unstated
length still skips with its rsID.

At a mirrored site the drafter requires that the deletion's locus is `same_event` and the
mirrored insertion's locus is not (RM536). Select local witnesses with `--clinvar-cache`
and `--clinvar-gkm-cache`. The skip warning counts annotations and names the witnesses
that answered or says how to supply one. Only `enrich` credits witnesses, at resolution.
On `clinpgx_2026-08-05` and `ensembl-variation-2026_07_13-vep116.0`, 114 candidate
carrier rows span 27 rsIDs. With `clinvar_2026-12-08` and `clinvar_gkm_2026-11-29`,
four of the 13 mirrored sites pass, bringing the draft to 82 carrier rows at 18 rsIDs.

`clinpgx check` can compare the level of a cited deletion even when the genotype
spelling changed. A stale level fails `strict`. This check needs only the ClinPGx snapshot.
The unmatched warning now gives two lines when both kinds of miss occur. Each puts
“cited” or “uncited” before “authored annotation(s)” and says “no matching genotype in the ClinPGx snapshot”.
Only uncited misses carry the reminder that a curator may annotate what ClinPGx has not.

## 2026-12-23 — RM647: dbSNP history declares how both tables compare rsIDs (a minor, for 0.14)

The registry can read the same `KEY_COMPARES` entry the local reader uses for each of
`merged.rs` and `unsupported.rs`. Both compare the number in an rsID with the stored `BIGINT`
and return the row under the requested spelling. This also keeps DuckDB from rounding
`rs345.1` into a match for rs345. The lane stays local.

## 2026-12-23 — RM587: selector counts join the ordinary meta rows even among rules (a minor, for 0.14)

The manifest now indexes `meta.parquet` directly, skipping rule rows. A count and a
trans condition can share the same members (RM28). Both evaluators return canonical
site keys. The Hart example credits its Ensembl placements, and the consumer join
now checks all eight loci.

## 2026-12-23 — RM587: Hart’s eye and skin rules retain their order and ties (a minor, for 0.14)

A `meta.csv` rule can wait for earlier rules to fail, count distinct variants or require
hits on opposite gene copies (RM28). The compiler puts these rows in `meta_rules.parquet`
so existing readers cannot mistake them for independent combinations. The format evaluator
keeps conflicts and withholds an answer when missing calls could change it. The new
`hart_2013` example exercises all three ranks of the eye tree and the two independent
skin decisions. A multinomial model can also state the class probability below which
a consumer names no outcome (RM653 part 2).

## 2026-12-23 — RM656: hosts can read every spellable symbolic deletion from `enrich` (a minor, for 0.14)

`EnrichmentResult.spellable_deletions` gives a host the position, symbolic token and spelled
REF and ALT for each distinct deletion in the request. `spellable_deletions_not_checked`
says whether that list is whole: it names a reason whenever some candidate's reference window
could not be read, so an empty or short list is never mistaken for a complete answer. The same warning still shows only the first few examples.

## 2026-12-23 — RM620: `draft-model-terms` drafts a class model from a wide supplement (a minor, for 0.14)

Repeat `--class-column CLASS=HEADER` for each non-reference class and state `--reference-class` and
`--class-sign`. The drafter writes one multinomial outcome per class and the terms for each equation.
Name the intercept row with `--intercept-row` or the report tells you it drafted no intercepts.
`--packed coefficient` applies to every class column. The report counts appends by class and leaves
existing rows unchanged.

## 2026-12-23 — RM633: each rsID says whether the answer store replayed dbSNP's answer (a minor, for 0.14)

`check_rsids` now returns `RsidStatus.replayed` for each id. It is `True` for a stored answer,
`False` for a fresh request and `None` when the batch failed, never ran or the client supplied
only records. A completed batch still sets `live_asked=True`. When the placement witness and the
merge check share a record, `enrich()` keeps the source of the first read. For the same detail by
UID, `EutilsClient.esummary_answers` returns `SummaryAnswers` with the records and their sources.

## 2026-12-23 — RM583: a host can read each cache lane's licence sources (a minor, for 0.14)

The enricher's `CacheLane.licence_sources` names the keys to look up in `licensing.TERMS_BY_SOURCE`.
A host can now show MITOMAP's attribution requirement even though `terms`, the declared-use gate,
is `None`. Where the tuple is empty, `no_licence_sources_reason` explains why. No cache rebuild is needed.

## 2026-12-23 — RM628: consumers can read the Hub's release and tell why cache verification withheld an answer (a minor, for 0.14)

`download.published_release(lane)` returns the label the Hub publishes before a consumer spends
a pull. An unstated label gives `None` and a failed query raises `OSError`. Each `cannot_say` row
from `verify_lane` now carries a `cause` from `VERIFY_CAUSES`. When the Hub changes `release.json`,
the row's `published` label distinguishes another release from a rewrite under the same label
without a second query by the caller. The CLI still prints the human-readable reason.

## 2026-12-23 — RM626: `draft-model-terms` reads an estimate and its interval in one cell (a minor, for 0.14)

Use `--packed coefficient` to draft `-0.12` from Bell 2021’s `-0.12 (-0.14, -0.097)`. Repeat the
option for other numeric fields or pass their names as `packed` to `draft_model_terms`. The drafter
checks that the bounds contain the estimate, counts the intervals read and writes only the estimates.
A lone standard error in brackets still costs the row. The default reading is unchanged.

## 2026-12-24 — RM676: SCHEMAS states how a `jdf1` coefficient is spelled, and prints the vector's bytes (a patch, for 0.14.0)

SCHEMAS said a `jdf1` fingerprint renders numbers "in canonical decimal form", which reads as `0`, `1`
and `0.00001`. The bytes hash Python's float repr: 0 and -0 are `0.0`, 1 is `1.0`, 0.00001 is `1e-05`,
1e16 is `1e+16`, and `start` is a plain integer. A second implementation written from the old sentence
got another digest for every score with a whole-number or very small weight. The paragraph now says how
each slot is written and prints the pinned vector's exact bytes beside its digest; a test hashes those
bytes from the page with plain SHA-256, so the page cannot drift from the pin. No digest changes:
`jdf1` is frozen.

## 2026-12-24 — `v0.13.1`: format, compiler, enricher 0.13.1 (a patch, on `main`)

**Cut on 2026-12-24** on `cut/0.13.1` off `main`, merged at `12949e7a`, **published** to PyPI on 2026-12-24 (the lead,
under D3), tag `v0.13.1`; the six files' SHA-256 match PyPI's. Sixteen items since 0.13.0: RM651 (0.13.0's known issue: one malformed
reply no longer costs a whole gnomAD or E-utilities call), RM664 (a registry-stamped module's `content_signature`),
RM602 (a study lead's placement kept across `enrich --offline`), five compiler warnings explained (RM632, RM635, RM636,
RM649, RM655), RM603, RM657, RM662 (S256), RM659 (S255), RM661, RM419, RM654 and RM645, plus the 0.13.0 derivation record
naming RM601. Format moves only because the release record it carries gained this release's entry.

- **Versions and floors (one number per cut):** format 0.13.1, compiler 0.13.1, enricher 0.13.1; floors compiler `just-dna-format>=0.13.1`, enricher `just-dna-format>=0.13.1`, enricher `just-dna-compiler>=0.13.1`, enricher `just-dna-compiler[compat]>=0.13.1`. No third-party floor moved. PyPI's latest at the cut is 0.13.0 for all three.
- **Old-reader breaks:** none. No closed vocabulary gained a member and no public name is new.
- **The release record** (`RELEASE_RECORDS["0.13.1"]`): the warnings axis moved in 2 of 24 reference modules,
  cyp2c9_warfarin_grch37 (RM636's "no fill ran") and hfe_compound_het (RM649's rewording), declared; no other axis
  moved. RM664 changes only a compile given authority keys to strip, which the sweep does not pass.
- **The derivation record** (`DERIVATION_RECORDS["0.13.1"]`): one corrected derivation, `resolution.csv` (RM602).
  `needs_rederive("0.13.0", "0.13.1", table)` is `False` for every other table. RM651 corrects no row written before:
  no real reply has carried a malformed value.
- **Known issues:** INTEGRATION_0_13 § 4 stands, with RM651 marked fixed.
- **Residuals:** none from the sixteen; RM676 (a docs patch the pm placed in 0.13.1 if ready) was not built
  before the cut and goes to the next patch.
- **Gates at the cut:** the full suite on the cut branch (12900 passed, 157 skipped; three red: the two tests
  reading the unfilled gates line, and `test_every_residual_is_homed` on seven moved entries' `none.`, fixed in the next
  commit and every test reading the release record, the changelog, the upgrade note or the history rerun green there);
  the release sweep's gate; ruff, ruff format, mypy, the key type gate and the strict docs build green.

## 2026-12-23 — RM664: a registry-stamped module keeps its content signature through reverse (a patch, for 0.13.1)

`compile_module` now hashes the authored rows with the build and defaults it validated after stripping
the supplied authority keys. Previously, a key such as `module.namespace` could make the hash use
GRCh38 or the format's variant defaults. Recompile affected modules to recover the same
`content_signature` as the unstamped spec. The parquet bytes stay the same.

## 2026-12-24 — RM661: a drafted scored outcome's conclusion is left empty (a patch, for 0.13.1)

`draft-model-terms` (`prs_supplement_draft.draft_model_terms`) no longer writes a `<<REPLACE>>`
placeholder into the `identity` outcome's `conclusion`. A scored outcome may not assert a finding, so
the placeholder protected no decision and every author deleted it by hand. A complete draft now
validates without that edit. The compiler scaffold already left the cell empty, and its tests now
say so; an unfilled conclusion on a claim still blocks compilation. A re-draft over a module whose
outcome row still holds the old placeholder matches it as before and adds nothing.

## 2026-12-23 — RM651: gnomAD and E-utilities keep readable answers across batches (a patch, for 0.13.1)

A malformed record now withholds just its subject, including on E-utilities replay. A readable
absence counts as an answer. With no readable subject the client still raises its own error.
The literature pass warns in both modes and refuses a partial PubMed reply under `strict`.
Best effort keeps existing pins and can still retry fulltext and fill supplement flags.
An omitted dbSNP record supplies no placement witness. Currency checks consult history,
count every requested rsID in a partial check and warn about those still unanswered.
A repeat request for only unreadable UIDs raises `EutilsError`.
The gene pass and its command distinguish unanswered requests from confirmed absences.
Strict mode raises `GeneMetricsUnavailable` for unanswered constraint requests.
The frequency pass names unanswered alleles separately and bounds the examples in both modes.
gnomAD reads the exception chain when recording why a subject went unanswered.
A non-text seqrepo interval in the answer store warns and leaves the VRS id unset.
When a proxy lacks the full window, VRS can still mint the id from shorter slices.
Ensembl prefers a readable direct match even if a malformed neighbour names it as a synonym.
Other names of the malformed record are withheld without a GET.

## 2026-12-23 — RM645: the supplement draft test checks each empty map separately (a patch, for 0.13.1)

The group and group-kind assertions now type-check. The same sweep separated the re-asked and
re-derived lists and the comparisons of report keys with their frozen vocabularies. Tests only.

## 2026-12-23 — RM654: gene and trait hints report an unavailable service in one line (a patch, for 0.13.1)

When HGNC or OLS4 cannot answer, `hint gene` and `hint trait` name the service on stderr, say the
status is unknown, include the service error and exit 1. The commands still require a live lookup.

## 2026-12-23 — RM419: the resolver and LD client share Ensembl’s request budget (a patch, for 0.13.1)

At their default interval the two clients now use one pacing gate per process for `rest.ensembl.org`.
GRCh37 clients share their own host’s gate. An injected gate still takes precedence.

## 2026-12-23 — RM632, RM635, RM636, RM649, RM655: compiler warnings explain placement, reference gaps, phase and licensing (a patch, for 0.13.1)

`positional_rows_unjoinable` keeps “have no chrom+start”. It counts missing placements, several
loci, an allele that fits none, a conflicting authored cell and an undecided spelling separately
(RM632). `haplotype_site_without_ref` excludes refused rows even when `variants.csv` shares
a withdrawn rsID with a haplotype (RM635). It says “no fill
ran” once per module when a skipped fill leaves a needed reference empty. A header-only table
gets “resolution.csv was read and holds no rows” instead (RM636).
`diplotype_phase_ambiguous` qualifies “a phased consumer resolves it” with “where the sites share
one phase set” (RM649). `source_row_unused` and `source_terms_unrecorded` name the roster
the compiler read, `licensing.csv` or the deprecated `sources.csv`, and show up to three names
beside the total (RM655). The warning codes and the compiled tables stay the same.

## 2026-12-23 — RM602: `enrich` keeps placements used only by a study lead (a patch, for 0.13.1)

When a study names a variant by rsID and the variant gives only coordinates, the compiler can
join the two through `resolution.csv`. Repeated `enrich --offline` runs now preserve the placement
under the study's rsID. When `overrides.csv` supplies the placement, the original `not_found` row
survives for that correction to apply to. If an earlier run dropped it, restore the row from a
previous copy first.

## 2026-12-23 — RM603: `draft --allele` keeps CPIC's reference for the gene (a patch, for 0.13.1)

A fresh filtered CYP2C19 draft writes haplotype definitions and function rows for the requested
alleles plus `*38`, and diplotypes whose two alleles are in that set. It includes `*1` only on
request. In CYP2C9 the reference remains `*1`. The filter lists every kept name, including
G6PD's `B (reference)` or CFTR's `ivacaftor non-responsive CFTR sequence` when drafting those
genes. Each counts as kept but cannot be written as an allele name, so the draft adds two
“skipped” warnings, one for the haplotype definitions and one for the function row. The same
name now warns once across all its defining sites. If no single allele states every site, the
filter keeps only the requested names and says so. Drafting still appends. To review the
difference without retaining earlier rows, draft into empty tables.

## 2026-12-23 — RM657: unchecked releases name their layer (a patch, for 0.13.1)

The dataset currency line and verification record's `detail` now show entries such as
`clinvar/resolution clinvar_2026-06-27`. A second layer at that release has its own label and
still counts separately. Re-enrich and recompile to carry the new wording into
`manifest.verification.checks`. An offline skip preserves an earlier completed comparison on
unchanged authored inputs, so refreshing that text takes a new comparison.

## 2026-12-23 — RM662 (S256): every verification record with findings names its rows (a patch, for 0.13.1)

The compile's `verification_findings_recorded` warning tells the author to read the record's `detail` for which rows.
Two enricher records published findings with `detail` unset: the online `rsid_currency` record and `variant_impact`.
`rsid_currency` now names its rsIDs grouped by dbSNP's state (`merged` naming the surviving id, `withdrawn`, `absent`) or,
for a live id with a warning, by the warning's code; `variant_impact` names its variants grouped by the finding's
`kind`. Both are capped through `verification.examples`. `detail` is prose outside every signature, so no digest moves.
An AST walk now asserts that every `ran(...)` call in the enricher passes `detail=`.

## 2026-12-23 — RM659 (S255): `enrich_expression`'s plan counts the window inclusively (a patch, for 0.13.1)

`enrich_expression` priced its window as `end - start` bases, while the query it prices asks the Atlas for the
1-based inclusive `[start, end]` (`end - start + 1` positions, the proto's `[start - 1, end)`). Every plan was one
base short (S255: HFE 6:26092903-26092923 planned 60 SNVs, the live Atlas answered 63), and a one-base window
planned 0 SNVs and 0 seconds. `estimated_snvs`, `estimated_seconds` and the `querying N bp` line now count
`end - start + 1`, so each plan rises by `SNVS_PER_BASE` (3): a consumer pinning 60 for that window reads 63.
`AtlasClient.score_interval`'s docstring said `[start, end)`; it now says both ends are inclusive. A new test
drives the real client against a fake service that answers three SNVs per position of the interval it receives,
and asserts the plan equals the query's candidates, for that window and for a single base.

## 2026-12-23 — the 0.13.0 derivation record names RM601 (a patch, for 0.13.1)

`DERIVATION_RECORDS["0.13.0"]` shipped empty, but RM601 is a corrected derivation: `enrich --rederive` on a
coordinate-only haplotype site writes its authored alleles as ALTs into `resolution.csv` where 0.12 wrote none
(INTEGRATION_0_13, corrected derivations). The record now names it, so `needs_rederive("0.12.3", "0.13.x",
"resolution.csv")` answers `True` from 0.13.1 on; the 0.13.0 wheel answers from its empty record.

## 2026-12-23 — `v0.13.0`: format, compiler, enricher 0.13.0 (a minor, the `0.13` branch)

**Cut and published on 2026-12-23** (all three packages, by the lead under D3; tag `v0.13.0` on 7c204034, CI run
51255116300 green, the 30 lane gates green, PyPI's six files equal to the tested ones by SHA-256) from `cut/0.13.0`, after `main`'s patches through RM647 part 1 and S249 were merged in. An odd
minor (fixes and decided work): its row's 23 items, after two review rounds (below), and the consumers' preview,
sent at d537508f; INTEGRATION_0_13 § 5 names what changed since.

- **Versions and floors (one number per cut):** format 0.13.0, compiler 0.13.0, enricher 0.13.0; floors compiler `just-dna-format>=0.13.0`, enricher `just-dna-format>=0.13.0`, enricher `just-dna-compiler>=0.13.0`, enricher `just-dna-compiler[compat]>=0.13.0`. No runtime third-party floor moved; the dev group gains the type stubs RM544's strict check reads (types-PyYAML, types-protobuf, types-openpyxl, grpc-stubs). PyPI's latest at the cut is 0.12.3 for all three.
- **Old-reader breaks: raise the format floor first.** Four new warning codes (`haplotype_site_without_ref`,
  `citation_not_open_access`, `symbolic_deletion_spellable`, `study_effect_units_disagree`), the compiler's
  `repeated_in_batch` row status, and `VerificationRecord.drafted_copies` under `extra="forbid"`, written even when
  null, so a 0.12 reader refuses every verification record a 0.13 enricher writes (INTEGRATION_0_13 § 1). A 0.12.x
  enricher still imports against the 0.13 format and compiler: the six private names RM544 made public keep their old
  spellings as aliases until the next major.
- **The release record** (`RELEASE_RECORDS["0.13.0"]`): measured against published 0.12.3 over the 24 reference modules.
  `content_signature` moved on 7 (RM545's DOI and CURIE key forms), `studies.parquet` gained `variant_loci` on the 14
  carrying studies (RM604, so `artifact.digest` moved there), `verification.checks` on the 18 carrying verification
  records (RM560's `drafted_copies`), and warnings on 2 (RM593, RM605).
- **The derivation record** (`DERIVATION_RECORDS["0.13.0"]`): empty, examined: no derived row a 0.12 enricher wrote is
  corrected; the record's comment names each item and why.
- **Reviews:** round 1 (three-leaf, on 9ebfd412) gave six classes, all built into the release: C1, a blocker (the
  aliases above), K1 with C2 and C3 (RM646 reads every leaf of a reply), C4 (CIViC drafts are a fixed point of
  `upgraded()`) and C5 (no `assert` in shipped code). Round 2 (three-leaf, on acceb77f) found no blocker.
- **Known issues:** INTEGRATION_0_13 § 4: RM637, RM642, RM643, RM647 parts 2 and 3, RM633, and RM651 (round 2's
  classes, for 0.13.1).
- **Residuals:** each shipped item's, in ROADMAP_HISTORY; RM650 (the gene fold RM545 parked) filed at the cut.
- **Gates at the cut:** the full suite on 903615a7 (12762 passed, 156 skipped; the two tests that read this unfilled
  line deselected, then run green after it was filled); ruff (check and format), the key type gate, strict mypy (0
  errors over 219 files) and the strict docs build green after the release record was formatted; the release sweep's
  gate covers the measurement; the docs pass re-ran the user guides on scratch copies and its nine differences are
  fixed in this cut. The cache-lane gates and CI (`ci.yml`) are run at the merge into `main`.

## 2026-12-23 — RM646: a malformed paging link can no longer end a GWAS download early (a minor, for 0.13)

The enricher checks the individual values it reads in JSON replies. A broken next link raises
`GwasError` even when the page itself is readable. OLS4's string `"false"` no longer marks
a term obsolete. ClinVar-GKM reports an unreadable release index and refuses malformed licence
or source records. Ensembl clients withhold corrupt stored answers or raise their own error
and remember the failure for the rest of the run.

## 2026-12-23 — RM624: fresh CIViC drafts need no upgrade and runtime checks survive Python optimization (a minor, for 0.13)

CIViC now writes `stat_significance=unknown` beside `direction` and `state`. Once the author fills
the genotype, `upgraded()` leaves the row unchanged. The extra value changes `content_signature`
for new drafts. Re-drafting in place leaves existing rows untouched.

The compiler and enricher now check their internal assumptions even under `python -O` (RM544,
review round 1). A guard checks all three packages for `assert` statements in shipped source.

## 2026-12-23 — a 0.12.x enricher still imports under the 0.13 format and compiler (review round 1 C1, for 0.13)

RM544 made six private cross-tier names public (`bin_groups`, `release_from_object`, `restamp_for_build`,
`retracted_but_placed`, `placed_withdrawals`, `TABLE_KINDS`) and kept an alias for one spelling only, so a host that
raised the format first, as the upgrade note says, failed at `import just_dna_enricher` on the published 0.12.3.
The old spellings stay as aliases until the next major, and a new test imports every cross-tier name of the newest
release tag against the branch.

## 2026-12-23 — SCHEMAS.md records who may set `pathogenic` and `benign` (docs, for 0.13)

The maintainer chose that the flags repeat the row's clinical call, whoever made it (RM640, RM641), and asked that the
docs say who may set them. SCHEMAS.md now lists the author, the three drafters that write a `clin_sig` call
(`clinvar_draft`, `mitomap_draft`, `pubmind_draft`) and `VariantRow.upgraded()`, which fills only an unset flag. A
new test holds the list equal to the enricher modules that derive the flags, so a fourth drafter cannot join silently.

## 2026-12-23 — RM646: clients handle a 200 with the wrong JSON shape (a minor, for 0.13)

A malformed JSON reply, including a wrong-shaped nested record, now raises the client's own error
or withholds the answer. The PMC ID converter keeps valid records alongside malformed ones.

## 2026-12-23 — RM640: PubMind drafts mirror definite calls in `pathogenic` and `benign` (a minor, for 0.13)

Definite PubMind drafts now pass `upgraded()` unchanged once the genotype is filled, closing RM624's exception. As in MITOMAP (RM641), the flags mirror `clin_sig` and only `clinvar` records ClinVar membership.

## 2026-12-23 — RM634: `lookup_citation` reports what Europe PMC serves (a minor, for 0.13)

`lookup_citation` now reports that Europe PMC serves the abstract without listing the paper as open access. Callers matching the old sentence can switch to `citation_not_open_access` on `Finding.message.code`.

## 2026-12-22 — RM544: the test suite fails on any warning (a minor, for 0.13)

The suite's warning filter turns every warning into a test failure, where it used to fail on deprecations only.
The wider filter failed four tests that left CSV files open (a `ResourceWarning` at finalisation the old
filter let pass); they now read each file whole. This completes D7's rule that a release ships with no
lint or runtime warning. Nothing a consumer calls changes.

## 2026-12-22 — RM544: all three packages pass strict mypy (a minor, for 0.13)

Slice 3 brings the enricher under the same check as the compiler and format packages. A caller can
now check the shapes of resolver answers, snapshot rows and injected clients. The enricher uses the
compiler's public `placed_withdrawals`, `retracted_but_placed`, `restamp_for_build` and `TABLE_KINDS`
and the format package's `bin_groups` and `release_from_object`. These are the same operations and
table roster the packages already shared. A caller importing `_TABLE_KINDS` from
`just_dna_compiler.compiler` still gets the same tuple. The file formats and runtime dependencies
stay the same.

## 2026-12-22 — RM638: the strand test distinguishes an absent site from an unreachable request (a minor, for 0.13)

The supplement draft test checks the tuple length before giving the Ensembl stub a pair of
alleles. The type checker can now verify the assignment. As before, `None` records an unreachable
request and `()` leaves the site out of the stub.

## 2026-12-22 — RM544: the format package passes strict mypy (a minor, for 0.13)

Slice 2 adds the format package to the same strict check as the compiler. The generated JSON
schemas are unchanged. `field_vocabularies` stays the one route to a field's vocabulary and now
returns the typed `Vocabulary`, refusing a marker in another shape; the authoring reference's
return is typed (`AuthoringReference`, `FieldDescription`); `key_fields_of` is the one reader of a
model's `_KEY_FIELDS`. A validator called with no field name, and a timestamp that is not text,
are refused with `TypeError`. The enricher follows in slice 3.

## 2026-12-22 — RM544: the compiler passes strict mypy (a minor, for 0.13)

CI runs `uv run mypy` before the tests. It checks the compiler in strict mode with the Pydantic
plugin and `disallow_any_explicit`. `authoring_requirements` returns the typed dict
`AuthoringRequirements`, with the same keys as before. `HintReport.requirements` has no default now and
follows `csv_out`. A list cell that is not a list of strings is refused by column name.
The compiler checks every row against the expected model after a table lookup and reports the
first mismatch even under `python -O`. Format and enricher follow in separate slices.
All three packages ship `py.typed`, so a consumer's type checker can now check calls against their
hints. The compiled tables and manifest stay the same.

## 2026-12-22 — RM639: the deprecated cache reports study unit conflicts exposed by placement (a minor, for 0.13)

When the deprecated `ensembl_cache` fill brings studies with different effect units together,
`compile` now reports `study_effect_units_disagree` for the new sites. Any pre-flight warning
keeps its original count. With a `resolution.csv`, the pre-flight covers those placements itself.

## 2026-12-22 — RM562: CIViC drafts keep every evidence item sharing a row (a minor, for 0.13)

CIViC now writes one conclusion per variant and one per rsID and PMID pair, naming every evidence
item behind it. The draft keeps all distinct disease ids and variant disease names and reports how
many additional items each table folded. `append_partial_rows` reports a repeat of a new key as
`repeated_in_batch`. Only a match in the file is `already_present`. Existing rows stay untouched.

## 2026-12-22 — RM560: one edit on a drafted table counts only independent comparisons (a minor, for 0.13)

ClinPGx and CPIC skip rows still copied from the release being checked. ClinVar keeps the full
comparison for concordance and counts independent loci separately. Verification records gain
`drafted_copies`. Even undrafted modules carry the key with a null value, so upgrade format
before reading records from a 0.13 writer. The drafter's `draft_rows.csv` stays local. Without it the whole-table rule still applies.

## 2026-12-22 — RM561: `cache status` shows when and by which builder a lane was built (a minor, for 0.13)

`LaneStatus` now carries `built_at` and `builder_version` from a present snapshot's `release.json`.
`cache status` prints each value the file states before the size. A caller can tell which builder
made a snapshot even on the day a fix shipped.

## 2026-12-22 — RM630: the AlphaGenome check distinguishes an unplaced row from a snapshot miss (a minor, for 0.13)

`VariantImpactResult.unanswered` now says `unplaced` when the check has no allele to look up.
One warning groups those rows by cause and gives a count and examples for each. A lookup that
finds no score still says `absent_from_snapshot`. Both count towards the distinct variant total.

## 2026-12-22 — RM624: panel drafts carry the direction of a definite clinical call (a minor, for 0.13)

ClinVar, MITOMAP and PubMind now write `direction` and `stat_significance=unknown` when they fold a
call into `state`. A stub leaves both blank. Fresh drafts with folded calls change `content_signature`.
Existing rows stay untouched. PubMind rows still report `needs_upgrade` because the upgrade also
fills a ClinVar flag.

## 2026-12-22 — RM545: equivalent DOI and ontology CURIE spellings share a content signature (a minor, for 0.13)

`content_signature` now hashes the bare lower-case DOI and sorted ontology identifiers in
`PREFIX:accession` form. A DOI URL and the same DOI written bare hash alike, as do `EFO_0004340`
and `efo:0004340`. Authored cells and gene case are unchanged. The [upgrade note](history/INTEGRATION_0_13.md#corrected-derivations)
names the reference modules whose signatures move under this corrected derivation.

## 2026-12-22 — RM605: study units survive differences in spacing (a minor, for 0.13)

When supporting studies differ only in whitespace, `weights.parquet` now carries the first
stated `effect_unit` in file order. Case still matters. If units disagree, the column stays
null and `validate` and `compile` each give one `study_effect_units_disagree` warning with the
site count and examples. Recompile to pick up the correction. The study rows and
`content_signature` stay the same.

## 2026-12-22 — RM611: a supplement re-run names differing terms (a minor, for 0.13)

From S225 (just-module-creator). `SupplementDraftResult.report` keeps the `model_terms.csv` append report.
The CLI now distinguishes a repeat from a changed weight, shows both values and leaves the stored row alone.

## 2026-12-22 — RM615: each supplement group carries its kind (a minor, for 0.13)

From S228 (just-module-creator). `SupplementDraftResult.group_kinds` labels each group with a member of
`PRS_SUPPLEMENT_GROUP_KINDS`. A caller can count a drafted indel once even when it also needs review.

## 2026-12-22 — RM601: coordinate-only haplotypes gain allele IDs where the sequence permits (a minor, for 0.13)

On the authored branch, `enrich` now records the site's non-reference haplotype alleles in
`resolution.csv`. Re-derive and recompile to pick up the IDs in `haplotypes.parquet`. Both
spellings of the CYP2C9 deletion in S222 now join by one ID. For a precise `<DEL:n>`,
`symbolic_deletion_spellable` gives the bases at the stated anchor when the reference can
supply them. The symbolic allele keeps its spelling and has no ID.

## 2026-12-22 — RM604: reverse keeps a placement filed only under a study's lead rsID (a minor, for 0.13)

When a study named a variant by rsID and the variant was authored by coordinate, reverse could
lose the `resolution.csv` row that joined them. The study now carries that placement in
`studies.parquet.variant_loci` when no variant table carries the key. Recompiling restores the
same study evidence on weights. The new column changes `artifact.digest` on every module with
studies, even when all its values are null.

## 2026-12-22 — RM593: the compiler names haplotype sites missing an implied reference base (a minor, for 0.13)

A haplotype carries the reference at each site of its gene it omits. When the positional fill leaves
`ref` empty there, `validate` and `compile` now warn once per gene and reason, even under `strict`.
Each example gives the site and how many haplotypes need the missing base. That includes a site
with both coordinates when several loci can host its allele. The new `haplotype_site_without_ref`
code needs a 0.13 format reader. The fill and the parquet rows stay the same.

## 2026-12-22 — RM610: plan an expression query without contacting the Atlas (a minor, for 0.13)

`enrich_expression(..., plan_only=True)` checks the inputs for a writing run and resolves the interval
even offline. It stops before connecting and writes nothing. A successful plan sets `result.planned`,
so a caller can distinguish it from a query that found nothing without matching warning text.
Plans and queries both return `estimated_snvs` and `estimated_seconds` once the interval is known.
`alphagenome expression --plan` shows the interval, score threshold, row cap and cost. `--dry-run` alone
still queries without writing.

## 2026-12-22 — RM612: `verify_lanes` returns the directory `cache verify` checked (a minor, for 0.13)

Hosts can call `just_dna_enricher.caches.verify_lanes(names)` to get each lane's directory and file
verdicts in one call. The command uses that same call, including its `.env` lookup and optional repair.
An absent lane still names the directory checked. The command's output and exit codes stay the same.

## 2026-12-22 — RM616: injected clients can report GWAS attempts and stream Atlas pages (a minor, for 0.13)

`enrich_gwas` now spells out the six members a stand-in needs in the `GwasClient` protocol.
`GwasCatalogClient.page_requests` counts association-page attempts, including retries. A stand-in
that supplies the same read-only counter gets the same accounting, even when a page times out.
Without it, `requests_made` still counts returned pages and size refusals as in 0.12.2. Both paths
add the study links the pass had to follow.

With the answer store enabled, `enrich_ld_pairs` and `LdClient.pairwise` share the release read
through the client's public `endpoint` and `release()`. The pass no longer calls a private client
method to label a pair.

`AtlasClient.iter_interval` yields one page of scores at a time. `score_interval` collects those
pages in order as before. `enrich_expression` uses the public iterator when available, so it can
stop at the page that takes it over the row cap. A stand-in with only `score_interval` still works.

## 2026-12-22 — RM613: a host can tell its own checks from an upload's answers (a minor, for 0.13)

From S227 (just-dna-registry). When a host skips a check, `verification.json` can still carry the publisher's
answer under the host's block-level `producer`. `EnrichmentResult.own_verification_records` holds what the run
would have written on its own, including that skip. The host can now compare whole records after one run.
Every record in the written document absent from the list came from the upload. The merge still preserves
an author's earlier answers under RM72, and the document and compiled manifest keep their existing shape.

## 2026-12-22 — RM606's minor half: `GwasResult.unanswered` names the rsIDs whose pages timed out (a minor, for 0.13)

0.12.1 kept the GWAS pass alive through a slow Catalog page and named the rsIDs it could not answer in a warning and
in the CLI's count, but the result carried them only on a private attribute, because a new public field is minor
scope. They are now a public field, `GwasResult.unanswered: list[str]`, the same name and shape as
`FrequencyResult.unanswered`: no row from a timed-out rsID's partial pages, and never in `missing`, which stays the
Catalog's empty answer. The CLI reads the field; its line is unchanged. The field has a default, so code that builds a
`GwasResult` keeps working; `dataclasses.asdict` gains the key. The test that once asserted the field's absence now
asserts its presence, and failed on the patch's code before the change.

## 2026-12-23 — S249: a conclusion register keeps the finding and may leave out what its reader does not act on (docs only, for the next format patch)

From S249 (just-module-creator, for just-dna-curation). `conclusion_lay` and `conclusion_concise` were described as
"the same claim as the detailed conclusion", which left open whether a lay wording may route a prescriber's dosing
instruction to the prescriber. Both descriptions, and SCHEMAS.md, now say what RM302 meant: the same finding, never a
softer or stronger one. A lay wording may give an action aimed at a professional as a referral to them; a table cell
leaves detail to the detailed wording. No value, check or key changes.



## 2026-12-23 — RM647 part 1: the dbSNP history lane reads a bare number as the rsID it names (a patch)

`dbsnp_history._lookup` dropped the first two characters of whatever it was asked, so `12345` answered rs345's
record through `check_rsids`, `classify_rsid` and `lookup_variant` (the registry met it in production). It now
reads an asked id as every other keyed reader does, so `12345`, `RS12345` and ` rs12345` are rs12345. Declaring
the compare in `KEY_COMPARES` (parts 2 and 3) stays for 0.14.

## 2026-12-22 — S245: `RsidStatus.live_asked` says that `True` includes a stored answer (docs only, for the next enricher patch)

From S245 (just-module-creator). `RsidStatus.live_asked` is `True` for an rsID the answer store replayed, as for one
`esummary` fetched: with a store on, the batch asks `einfo` for dbSNP's build once per run and replays only an answer
stored under it. The field's comment, `check_rsids`' docstring and ENRICHER.md named two cases and not this one; they
now say so and point at the run's answer-store usage for whether a request went out. The value does not change. A
per-id field saying which is RM633, a minor proposed.

## 2026-12-22 — `v0.12.3`: format, compiler, enricher 0.12.3 (a patch, on `main`)

**Cut on 2026-12-22** on `cut/0.12.3` off `main`, merged at `192a2c51`, **published** to PyPI on 2026-12-22 (the lead,
under D3) and tagged `v0.12.3` there. Twelve
items since 0.12.2: duckdb 2 supported (RM629), gnomAD's multi-allelic rsID answered (RM631), the AlphaGenome check
reaching rsID-only rows (RM630), three supplement-drafter fixes (RM622, RM626, RM627), RM617 to RM619, RM621, RM623
and S244. Format moves only because the release record it carries gained this release's entry.

- **Versions and floors (one number per cut):** format 0.12.3, compiler 0.12.3, enricher 0.12.3; floors compiler `just-dna-format>=0.12.3`, enricher `just-dna-format>=0.12.3`, enricher `just-dna-compiler>=0.12.3`, enricher `just-dna-compiler[compat]>=0.12.3`. One third-party floor moved: the enricher's `duckdb>=1.3.0` (from 1.1.0, RM629). PyPI's latest at the cut is format 0.12.1, compiler 0.12.1, enricher 0.12.2.
- **Old-reader breaks:** none. No closed vocabulary gained a member. New public names: the enricher's
  `parquet_reads.is_database_open_failure` (RM629); `scaffold.COMPANION_KINDS` gains two keys (RM619).
- **The release record** (`RELEASE_RECORDS["0.12.3"]`): a measured zero. 24 reference modules compiled under 0.12.1
  (no compiler 0.12.2 exists) and 0.12.3 from one spec root moved on no axis; RM621's narrowed warning fires the same
  findings over the corpus, and RM619 changes only what `scaffold` writes.
- **The derivation record** (`DERIVATION_RECORDS["0.12.3"]`): one corrected derivation, `resolution.csv` (RM631): a
  gnomAD rsID batch carrying a multi-allelic rsID answers where 0.12.2 lost the whole link. `needs_rederive("0.12.2",
  "0.12.3", table)` is `False` for every other table.
- **Known issues:** none new; INTEGRATION_0_12 § 4 stands, with RM617 marked fixed.
- **Residuals:** RM632 (from RM627); RM626's minor half (`--packed FIELD`) stays open for 0.14; the correspondence
  seat's duckdb 2.0.1 lock merges after this publish, so CI keeps exercising 1.5.6 until then.
- **Gates at the cut:** the full suite on 82e0083f (11261 passed, 156 skipped, 1 xfailed; two red: the unfilled gates
  line, read by two tests, fixed in the next commit and their tests rerun green); ruff, the key type gate and the
  strict docs build green; the release sweep's gate covers the measurement; the 30 cache-lane gates and CI (`ci.yml`)
  green at `192a2c51`; the six published files are the tested ones by SHA-256.

## 2026-12-22 — RM630: the AlphaGenome check looks up rsID-only variants (a patch, for 0.12.3)

From S242 (just-module-creator). `alphagenome check` used to skip every rsID-only row and count
them all as one variant. It now reads their placements from the module's `resolution.csv`, applies
`overrides.csv` and checks the ALTs named by each genotype. Two genotypes of one rsID still count
once. Rerun the check to refresh the verification record. A row nothing places still appears under
`absent_from_snapshot`.

## 2026-12-22 — RM627: draft a supplement by rsID without reading coordinates from another build (a patch, for 0.12.3)

From S240 (just-module-creator). `just-dna-enricher draft-model-terms` now accepts `--column chrom= --column start=`
to leave the paper’s coordinates unread without editing the sheet. An empty or blank header skips even a
matching alias such as `Position`. The report names the skipped fields alongside the dropped columns.
`effect_allele` and `coefficient` still need headers.

## 2026-12-22 — RM626: the supplement drafter reads a typeset minus sign (a patch, for 0.12.3)

`draft-model-terms` now drafts `−0.12` as `-0.12`. It reads U+2212 as a minus sign
in frequencies and positions too, with the same bounds as before. A leading en dash and a coefficient
printed with its interval in the same cell still give `invalid coefficient`. The rules for authored
`model_terms.csv` are unchanged.

## 2026-12-22 — RM631: a multi-allelic rsID no longer sinks gnomAD's rsID batch (a patch, for 0.12.3)

From S243 (just-module-creator). gnomAD's API now sends "Multiple variants found" for a multi-allelic rsID (`rs334`)
with no `path`, and out of alias order, so `resolve_rsids` raised before its `variant_search` reroute and the whole
batch was lost: `model_frequencies` raised `FrequencyUnavailable`, and the resolver chain's gnomAD link failed whole,
with no workaround. In a batch carrying the pathless message, every `null` node with no error of its own is now
rerouted through `variant_search`; an absent rsID comes back empty there and stays "not found", never unanswered.
The frequency and constraint passes still raise on it.

## 2026-12-22 — ENRICHER.md's cache table: six published lanes no longer read "repo not created yet" (docs only)

Found while answering S244. The CIViC, ClinPGx drug labels, STRchive, MITOMAP, ClinVar-GKM and Open Targets
repositories on Hugging Face are all public and ungated, and each carries a `release.json` (read 2026-12-22). The
table's publish column still said each repository was "not created yet". The cells now name the repository and its
licence only; `docs/UPSTREAM_DATA_SOURCES.md` keeps which release each one publishes.

## 2026-12-22 — S244: the missing-AVI-snapshot warning names the pull (a patch, for 0.12.3)

`check_variant_impact`'s `no_reference` warning said the AVI snapshot "is never fetched" and named only
`alphagenome build --input`, a route open only to an eligible holder of the 88.5 GB source. The lane has been
published since RM198, and `just-dna-enricher cache pull --only alphagenome_avi` provisions it under the default
`--use`, since its terms permit commercial use. The warning now names the pull first, keeps the build for a holder of
the source, and says that only the source is behind the gate. The sentence also lands in a skip record's `detail`,
which no signature covers, so a re-run rewords the record and moves no digest. A test finds the lane by its resolver
and holds the warning to that lane's pull. The absent-snapshot test lost a `tabix` mark it never needed, so it now
runs where `tabix` is missing. ENRICHER.md's cache table said the lane's repo was "not created yet".

## 2026-12-22 — RM629, halves 2–4: a damaged file still falls back under duckdb 2 (a patch, for 0.12.3)

Found by the correspondence seat's duckdb 2.0.1 lock trial. duckdb 2.0 raises the bare `duckdb.Error` for two damages
that 1.x typed: a parquet footer length past the file ("Footer length error in file", was `InvalidInputException`)
and a `.duckdb` whose block checksum no longer matches ("Corrupt database file:", was `IOException`). So the snapshot
readers re-raised a damaged parquet instead of naming the file and the repair, and RM344's fallback from a damaged
`ensembl_variations.duckdb` to the parquet snapshot crashed. `is_parquet_read_failure` now takes the footer message,
the new `is_database_open_failure` takes either spelling of the checksum failure, and the two Hugging Face reads in
`remote.py` go through the same predicate. A foreign schema is still a `BinderException` and still passes through.
Two tests no longer depend on the major: no `COPY … TO ?` (1.x binds the destination first, 2.0 in textual order),
and a `DESCRIBE` result is fetched before the connection is reused. `test_duckdb_read_failures.py` holds both majors'
spellings, since the suite runs one duckdb at a time.

## 2026-12-22 — RM629, its first half: the enricher's key compares read on duckdb 2 (a patch, for 0.12.3)

`just-dna-enricher` 0.12.1 declares `duckdb>=1.1.0` with no ceiling, so an install that is not locked takes duckdb
2.0.1, which refuses the arrow lambda (`x -> ...`) that `key_compare` builds for a folded or multi-member key: every
gene-keyed lookup failed with `BinderException: Deprecated lambda arrow`. Both sites now spell `lambda x: ...`, which
duckdb reads from 1.3.0 on, so the enricher's floor rises to `duckdb>=1.3.0` (every known consumer locks 1.5.6). A guard
test refuses the arrow spelling in the enricher's SQL. Two damaged-file fallbacks still crash on duckdb 2 (RM629's
second half, open): until it ships, a duckdb 2 install is not supported.

## 2026-12-21 — RM623: offline `lookup_variant` reads the bundle's local FASTA (a patch, for 0.12.3)

From S235 (just-dna-registry). Under `offline=True` the lookup never read `clients.ensembl.sequences`, so a dbSNP-history
indel a local FASTA could anchor read "needs a reference anchor". The bundle's source now passes through
`sequences.held_by_one_run`, as the assertions and PGx passes do: a local FASTA serves offline, any other source is set
aside offline. Online is unchanged.

## 2026-12-21 — RM621: a genotype named as a comparison group no longer reads as copied text (a patch, for 0.12.3)

From S234 (just-module-creator, for a module repository). `conclusion_names_other_genotype` fired on 24 of 24 rows
whose conclusion names the baseline the row's figure is measured against (*"Here you are compared with people who
carry C/C; …"*). A genotype that `compared with`/`to`, `relative to`, `versus`, `vs` or `than` introduces earlier in its
clause is no longer another genotype; it still counts as the row naming its own. The warning's text and code are
unchanged. Measured over 874,939 rows: the same ten findings before and after.

## 2026-12-21 — S236: INTEGRATION_0_12 names both rows that carry `authority=dbsnp` (docs only)

The RM519 bullet and consumer step 3 said `authority=dbsnp` marks a live dbSNP placement. The history lane's own
placement of a withdrawn id carries it too (`source=cache`, release named, offline as well); `source` tells the two
apart. The code is unchanged.

## 2026-12-21 — RM622: `draft-model-terms` refuses a workbook by name instead of failing in the decoder (a patch, for 0.12.3)

From S233 (just-module-creator). An `.xlsx` supplement failed with "'utf-8' codec can't decode byte 0xa6". The drafter
now reads the file's first bytes (decompressed for `.gz`) before decoding, and refuses a ZIP container (`.xlsx`,
`.ods`) or an OLE2 container (`.xls`) by name, with the format it reads: a UTF-8 tab- or comma-delimited text table,
optionally gzipped. The bytes decide, never the suffix. The docstring, the CLI help and ENRICHER.md say the same.


## 2026-12-21 — RM619: a scaffolded model brings its `meta.csv`, as an outcome row (a patch, for 0.12.3)

From S231 (just-module-creator). `scaffold.companions_for(["model_terms.csv"])` and `(["score_references.csv"])`
returned `[]`, though the compiler refuses a local model with no outcome row in `meta.csv`, and the `meta.csv` stub
was a claim row, so filling it did not help.

- **`COMPANION_KINDS`** gains `model_terms.csv` → `meta.csv` and `score_references.csv` → `model_terms.csv`,
  `meta.csv`. `companions_for` applies neither when `pgs.csv` is requested beside them: the author has said the model
  is bound, and a bound model takes no outcome row.
- **`scaffold_module`** writes `meta.csv` beside a local model as an outcome row: `members` and `link` are
  placeholders, `conclusion` is empty. Elsewhere its stub is unchanged.
- **For consumers:** a caller passing `COMPANION_KINDS` through, or calling `companions_for`, now gets the model
  companions; nothing else moves. No compiled module changes, so no release or derivation record is owed.
- **Guard:** a test scaffolds every `DRAFTABLE` kind alone and fails if one needs a table it was not given.

## 2026-12-21 — RM618: local Ensembl and ClinVar readers report missing columns in their own errors (a patch, for 0.12.3)

A readable snapshot could open and then fail on the first query with DuckDB’s `BinderException`.
The readers now raise `EnsemblReferenceError` or `ClinVarReferenceError` at open, naming the
reference, the missing columns and the command to pull that lane. A ClinVar placement lookup can
still use a snapshot with no clinical columns. With a wrong Ensembl schema, `enrich` still stops
when it needs to resolve a variant and warns when it only needs to check an authored pair.

## 2026-12-21 — RM617: a refused `strict` GWAS run no longer says it recorded rows (a patch, for 0.12.3)

For an association without a usable id, a p-value below float64's range or an unreadable effect,
`enrich_gwas` now reports the counts once under `strict`, in `GwasError`. The warnings that describe
which rows the pass kept still appear under `best_effort`. Page-size refusals and unanswered
requests still warn in both modes.

## 2026-12-21 — `v0.12.2`: enricher 0.12.2 (a patch, on `main`)

**Cut on 2026-12-21** on `cut/0.12.2` off `main`, merged at `5952e197`, **published** to PyPI on 2026-12-22 (the lead,
under D3) and tagged `v0.12.2` there: the enricher alone, for the 0.12.1 regression a consumer
found on its adoption branch (S229, RM616) and RM614 beside it.

- **Versions and floors (one number per cut):** format 0.12.1, compiler 0.12.1, enricher 0.12.2; floors compiler `just-dna-format>=0.12.1`, enricher `just-dna-format>=0.12.1`, enricher `just-dna-compiler>=0.12.1`, enricher `just-dna-compiler[compat]>=0.12.1`. No third-party floor moved. PyPI's latest at the cut is 0.12.1 for all three.
- **Old-reader breaks:** none. No closed vocabulary gained a member, and no public name was added or retyped.
- **The release record** (`RELEASE_RECORDS["0.12.2"]`): none is written. The compiler did not move, so nothing
  compiles differently, and format and compiler stay at 0.12.1.
- **The derivation record** (`DERIVATION_RECORDS["0.12.2"]`): examined, and empty. `needs_rederive("0.12.1",
  "0.12.2", table)` is `False` for every table: RM616 changes a count no table holds, and RM614 changes only what a
  refused `strict` run leaves behind, whose rows a best-effort run writes unchanged.
- **Known issues:** 0.12.1's `enrich_gwas(client=...)` regression (S229) is fixed. Filed from this patch's build:
  RM617 (a patch, decided: under `strict` the gwas pass still warns that rows were recorded before it refuses).
- **Residuals:** RM617 (RM614); RM616's minor half, a public page counter and a typed client protocol with its
  guard, is sized into 0.13.
- **Gates at the cut:** the full suite on db428528 (11141 passed, 157 skipped, 1 xfailed; three red: the unfilled gates
  line, read by two tests, and 0.12.2 missing from `test_first_seen`'s release list, both fixed in the next commit and
  their tests rerun green); ruff, the key type gate and the strict docs build green; the release sweep's gate covers
  the measurement; the 30 cache-lane gates and CI (`ci.yml`) green at `5952e197`; the two published files are the
  tested ones by SHA-256.

## 2026-12-21 — RM616: `enrich_gwas` accepts stand-in clients again and refuses before writing (RM614) (a patch, for 0.12.2)

In 0.12.1 a stand-in client could raise `AttributeError` before the first variant because the pass
read a private request counter. It now counts returned pages and reported size refusals for those
clients, as in 0.12.0. `GwasCatalogClient` still counts every page attempt. Both counts include
uncached study follows. A caller that replaces `gwas.GwasCatalogClient` with a factory, as some tests
do, keeps working too: the pass recognises its own client by the class as defined.

`gwas --strict` used to write the table and its licence row before refusing an unusable association,
an underflowing p-value or an unreadable effect. It now leaves both files untouched on any strict
refusal. Best effort still writes what the pass can record.

## 2026-12-21 — S228: which `SupplementDraftResult.groups` name is which kind is documented (docs only)

ENRICHER.md's section on drafting supplementary model terms now sorts the names in
`SupplementDraftResult.groups` into four kinds: drafted terms, refused ones, dropped zero
coefficients, and the indel note, which lists a term that also sits under its drafted arm. Only the
stub reasons are published as a set, and the refusal names are an open set. A public kind for every
group name is RM615, a minor (S228, just-module-creator).

## 2026-12-21 — `v0.12.1`: format, compiler, enricher 0.12.1 (a patch, on `main`)

**Cut on 2026-12-21** on `cut/0.12.1` off `main`, merged at `6be71aa0`, **published** to PyPI the same day (the lead, under
D3) and tagged `v0.12.1` there: the first patch after 0.12.0, eleven items built and landed
the night 0.12.0 was published (RM577 to RM579, RM585, RM590 to RM592, RM595 to RM597, RM606, RM612's patch half).

- **Versions and floors (one number per cut):** format 0.12.1, compiler 0.12.1, enricher 0.12.1; floors compiler `just-dna-format>=0.12.1`, enricher `just-dna-format>=0.12.1`, enricher `just-dna-compiler>=0.12.1`, enricher `just-dna-compiler[compat]>=0.12.1`. No third-party floor moved. PyPI's latest at the cut is 0.12.0 for all three.
- **Old-reader breaks:** none. No closed vocabulary gained a member (`test_old_reader_breaks` against `v0.12.0`).
- **The release record** (`RELEASE_RECORDS["0.12.1"]`): measured against the published 0.12.0 wheels, polars 2.2.0 and
  Python 3.14.8 on both sides, over the 24 reference modules: nothing moved on any axis. The record is that zero. Three corrections reach
  modules outside the corpus, and this entry is where they are declared (P3), as 0.8.5 declared RM438: RM577 (an `RS…`
  resolution key places its row), RM578 (`effect_unit` on a study joined by its lead rsID) and the warnings of RM578,
  RM579, RM590 and RM596. Recompile a module carrying any of those shapes.
- **The derivation record** (`DERIVATION_RECORDS["0.12.1"]`): `needs_rederive("0.12.0", "0.12.1", table)` is `True` for
  `sources.csv` (RM597, RM606) and `gwas_effects.csv` (RM606); `False` elsewhere.
- **Known issues:** 0.12.0's three found after the re-cut are fixed, but for RM578's reverse half (RM604, 0.13).
  Filed from this patch's builds: RM602, RM603, RM614 (patches, proposed).
- **Residuals:** each item's are in its ROADMAP entry: RM604 and RM602 (RM578), RM603 (RM595), RM614 and RM606's
  public field (0.13), RM612's `verify_lanes` (0.13), RM592's typed counter (the even minor after 0.12).
- **Gates at the cut:** the full suite on ce6ab1f0 (11127 passed, 157 skipped, 1 xfailed; four red: the unfilled gates
  line, and a record declaring on a still axis, both fixed in the next commit and their tests rerun green); ruff, the
  key type gate and the strict docs build green; the release sweep's gate covers the measurement; the 30 cache-lane
  gates and CI (`ci.yml`) green at `6be71aa0`; the six published files are the tested ones by SHA-256.

## 2026-12-20 — RM606: a slow GWAS Catalog page no longer costs the run its other answers (a patch, for 0.12.1)

`gwas` now allows 60 seconds to read an association page. One page for rs10455872 took 33 seconds
on every attempt, just over the old limit of 30. If a page still times out after retries, the
best-effort pass warns with the number of affected rsIDs and examples, then writes the other
answers. The CLI counts timeouts separately from empty answers. The pass adds no partial
associations or `not_found` row for a timed-out rsID. `--strict` refuses the timeout before writing.

## 2026-12-20 — RM612: `cache verify` finds the same directory as `cache status` (a patch, for 0.12.1)

When only the nearest `.env` named a lane's directory, `cache verify` could check an empty
default directory, report `absent` and exit 0. It now checks the directory `cache status`
reports, even when verify runs first.

## 2026-12-20 — RM590: validation and compilation distinguish a header-only `resolution.csv` from a missing file (a patch, for 0.12.1)

When `resolution.csv` contains only a header, `validate` and `compile` now say that the last run of
`enrich` placed no variants and point to `just-dna-enricher enrich --strict` for the reason.
The warning code stays `resolution_not_injected`. If the file is missing, the warning text is
unchanged. If two copies prevent a read, both commands still report the collision alone.

## 2026-12-20 — S227: a host's enrichment keeps an uploaded attestation's records of the checks it skips (docs only)

ENRICHER.md now says what a host gets when it runs `enrich()` over a `verification.json` the
publisher uploaded: every check the host's run skips keeps the publisher's record, because the
binding that protects an earlier answer (RM72) is one anyone holding the files can compute. It gives
a way to tell carried records from the run's own today. The library-side choice is RM613, a minor
(S227, just-dna-registry).

## 2026-12-20 — RM591: CIViC distinguishes missing and unreadable snapshots, and RM597: hand placements retain their licences (a patch, for 0.12.1)

When `enrich` cannot inspect the CIViC snapshot, the warning gives the path and the operating
system's reason. The refutation check now logs “no snapshot provisioned this run” only when
the snapshot is missing.

A full `enrich --rederive` used to remove a resolution licence from `sources.csv` even when a
hand placement kept in `resolution.csv` still cited that source. It now keeps the licence too.
The placement stays outside the run's checks, counts and minted ids. Keeping that licence row
is a declared correction (RM597), to be measured at the cut.

## 2026-12-20 — RM596: the phase check sees reference bases filled from resolution.csv (a patch, for 0.12.1)

Validation and compilation now compare diplotypes after filling `ref` in `haplotypes.csv`. On a
sparse CYP2C9 draft, that lets both warn when `*1/*71` and `*10/*12` give the same unphased
genotype and different conclusions. The warning stays advisory under `strict`. A site with no
known reference base can still hide the collision. This is a corrected derivation of
`manifest.compilation.warnings`, to be declared at the patch cut.

## 2026-12-20 — RM585, RM592 and RM595: ClinVar counts links at the role filter, reference checks name missing bases and CPIC drafts supply them (a patch, for 0.12.1)

ClinVar's “kept unjudged” warning now says where it counted the links. They passed the role
filter, but ranking and the PMID check can still leave them out of `studies.csv`.

The `reference_allele` record gives the number of resolved rows with no `ref` and examples of
their variant keys. They were never compared. When all lack a base, the check says
`nothing_to_check` instead of reporting a clean comparison.

CPIC drafts look for the one allele that states a value at every site in the gene before
applying `--allele`. For CYP2C19 that is `*38`. If none qualifies or several do, the draft
leaves `ref` empty for the gene and warns once with the reason. Otherwise it copies each
unambiguous single A, C, G or T from that allele into `haplotypes.csv` on new single-base
rows at the same site, even offline. New coordinate-only keys include that base. Appending
leaves older rows alone, so authors need to re-draft those rows to pick up the base.

## 2026-12-20 — RM577: the compiler matches resolution keys across spellings and uses study placements (a patch, for 0.12.1)

Two corrected derivations affect modules compiled from the same inputs. Recompile affected modules
to pick up the corrections. Neither requires an edit to the authored tables.

**RM577.** A placement filed under `RS10455872` or `Rs10455872` now fills a row keyed by
`rs10455872`. In `weights.parquet`, `chrom`, `start` and `end` can gain a position, along with
`ref`, `alts` and any recorded `vrs_id` and `vrs_spec`. Positional tables also receive the fill.
The compiler uses the canonical key for `resolution_signature`, and reverse writes that key
(`rs10455872`) in `resolution.csv`.

**RM578.** When a study names a variant by rsID and the variant names its coordinate, a placement
under the study's key now connects them in both directions. The study can supply the previously
null `weights.parquet.effect_unit`. The same evidence feeds `eur_only_evidence`, `outcome_healthspan`,
`outcome_lifespan` and `outcome_exceptional`. Both orphan checks recognize the placement.
Reverse still drops a placement carried only by the study lead, so keep the original
`resolution.csv` for recompilation.

**RM579.** Two copies of `resolution.csv`, one at the root and one under `derived/`, still refuse
validation and compilation. The refusal no longer tells the author to supply a missing file.

## 2026-12-20 — S222: a symbolic allele's anchor, and that nothing normalises it, are documented (docs only)

The allele grammar named VCF 4.4 for its notation but not for where the record sits, so an author reading `validate_allele`
put a `<DEL:1>` on the deleted base, one along from where a consumer reads it (S222, just-dna-curation, issue #57).
SCHEMAS.md's allele grammar and `vocab.validate_allele`'s docstring now say that `start` is the padding base before the
event (VCF 4.4 §1.6.1, item 4). They also say that nothing checks that anchor and nothing normalises a symbolic allele: it
carries no `vrs_id` or `left_aligned` verdict and is keyed as written. COMPILER.md's VRS section now says that a
`haplotypes.csv` site named by coordinate alone carries no id either. That gap, with a finding for a symbolic deletion the
reference can spell, is filed as RM601, a minor proposed. No code changed; a docstring only.

## 2026-12-16 — RM571: study drafts keep distinct analyses of one paper (a patch, for 0.12)

A full study draft now keeps both analyses of a variant in one paper when the compiler distinguishes
them by statistical test, phenotype class, age band or stratum. The hints lint accepts the same pairs.
A blank on either side leaves that distinction unknown. If several authored rows could match, a
draft reports `already_present` when one agrees with every stated incoming cell. Otherwise it
reports the differences against the first matching row in file order.

## 2026-12-16 — RM545: study drafts recognize citation spellings and keep distinct preprints (a patch, for 0.12)

On one variant, a draft now recognizes a bracketed PMID and its bare digits as the same citation.
It also recognizes a multi-PMID cell in either order. For a study with `pmid=NONE`, the DOI identifies
the preprint. A second preprint with a different DOI is appended, and a doi.org URL for the first
preprint leaves its authored row intact. Partial drafts matching on `pmid` and the hints duplicate
check use the same citation rule. A full draft still reports a different conclusion as `differs`.

## 2026-12-16 — RM570: CIViC and PubMind find an indel at every anchored spelling (a patch, for 0.12)

This is a corrected derivation. A re-run can change `clin_sig_concordance.csv` and
`clin_sig_authority_calls.csv`, their compiled parquets, and the associated source attribution in
`sources.csv`. The CIViC refutation and citation currency checks can change their findings and
detail in `verification.json`. A record at the module's spelling still answers offline. A miss
there is reported as incompletely checked when the run could not read through the repeat.

A rebuilt CIViC snapshot writes the leftmost GRCh38 alleles to `data/civic.parquet` for fourteen
curated names covering thirteen events. New panel drafts can therefore write different coordinates
in `variants.csv`, and `civic citations` can append previously missed papers to `studies.csv` at
the module's own coordinate. Drafting over an older module recognizes its existing spelling.

## 2026-12-16 — the query-shape timing test no longer fails on one stall of a shared runner (tests only)

`test_clin_sig_lookup_beats_the_or_chain_by_an_order_of_magnitude` timed the joined lookup once, and a stall on a
GitHub runner failed it on a commit that changed only documents. It now takes the best of three. A lookup that is
quadratic again is slow on all three, so the guard still catches it.

## 2026-12-16 — RM321: the flags description explains what reserving a tag means (a patch, for 0.12)

`describe_table` and the `variants.csv` reference now describe the reserved flags as labels whose names
are held for future use. Authors can use other labels too. The compiler lists those in its INFO note.
The `phased` column in `weights.parquet` records the separator in the authored genotype.

## 2026-12-16 — RM312: the CLI test reproduces a wrapped diagnostic at any terminal width (a patch, for 0.12)

The test supplies a 76-character relative filename and checks the rendered error box is 80 columns
wide. That places a line break inside “nothing will fetch it” wherever pytest creates its temporary
directory, so the assertion exercises the phrase that `cli_text()` must put back together.

## 2026-12-16 — RM344: an Ensembl cache serves parquet when DuckDB cannot open its database (a patch, for 0.12)

An Ensembl cache directory can now answer from its parquet snapshot when DuckDB raises `IOException`
opening `ensembl_variations.duckdb`. The resolver warns once by default, naming the file and quoting
DuckDB's full message. Without parquet it raises `EnsemblReferenceUnavailable`
with the same diagnosis, so an `enrich` run says the cache could not be asked and carries on. Passing
the database file directly raises the same type, with the remedy of pointing at a cache directory
holding the parquet snapshot.

## 2026-12-20 — RM580 to RM582: `enrich-pgx` reads PharmVar as CPIC's grade, its "function not assigned" as an absence, and the drafter's DPYD names (a patch, three declared corrected derivations, for 0.12)

Three defects in the allele-function check's two legs, reported by just-module-creator (S216 to S218):

- **RM581: PharmVar's `function not assigned` was read as a value.** No authored cell can equal it, so every allele no
  panel grades was a certain conflict and was counted as compared; for six genes (CYP1A2, CYP2A6, CYP2A13, CYP2C8, CYP3A4,
  CYP4F2) that was every claim. PharmVar's word now goes through the same closed map as CPIC's: its absence (and the
  `not available` its pages show) is no grade, silently, and any other word is withheld and named in one aggregated
  warning (`pharmvar: N allele(s) carry a function word this check cannot read`).
- **RM582: a DPYD name the drafter wrote was never compared.** `draft --gene DPYD` writes CPIC's `c.1905+1G>A (*2A)` as
  `c.1905+1G>A(*2A)`, and the check looked it up as written in a table keyed on CPIC's spelling, so all 14 such names went
  unchecked while the run read "none differs". Both sides now key through the drafter's translation, which moved to
  `cpic_notation.draft_name` (it was `pgx_draft._draft_name`, private). The drafter writes what it wrote before.
- **RM580: two legs stating one value are one finding.** PharmVar displays CPIC's grade (Botton et al. 2021, PMID
  32602114), so the PharmVar leg is a currency check against CPIC, not a second panel; an edited cell was reported twice.
  Where both legs state the same value, the run now reports one finding naming both
  (`CYP2C19*17: module says 'normal_function', cpic and pharmvar say 'increased_function'`; `FunctionConflict.also` names
  the second source, empty otherwise). Two different values, a release lag, are still two. The check still warns in both
  modes, now on the `clin_sig` exception's ground (a function grade is a clinical claim), and no severity moves.

**Corrected derivations, declared.** For a module naming an ungraded allele, `verification.json`'s and
`manifest.verification`'s `allele_function` record has fewer `subjects` and fewer `findings` (RM581); for a drafted DPYD
module, more (RM582). Every record the PharmVar leg answered gains one clause in `detail`: `PharmVar displays CPIC's grade,
so its leg is a currency check against CPIC, not an independent panel` (RM580). `findings` already counted alleles, not
sources, so the merge moves no count. Nothing authored moves; re-run `enrich-pgx` to apply them.

## 2026-12-20 — RM589: four reports give the path and reason when snapshot inspection fails (a minor, for 0.12)

The PubMind and ClinVar concordance legs now explain why an authority went unchecked.
The CIViC `published_refutation` skip keeps the inspection error in `verification.json`.
When ClinVar inspection fails, `assertions` tells the operator to fix access and `enrich`
prints the error in the `clin_sig` summary. The check outcomes and skip keys stay the same.

## 2026-12-20 — RM584: strict explains why variants remain unplaced (a minor, for 0.12)

`validate --strict` and `compile --strict` now tell the author when to enable resolution, run
`just-dna-enricher enrich` or supply coordinates. A missing key in a table points to the enrich
report and names the four possible causes. A rejected genotype points to the locus refusal.
The `unresolved_positions` code and opening words stay. Compiling without strict publishes the
rows unplaced.

## 2026-12-20 — RM586: re-enrichment replaces an empty run with `nothing_to_check` (a minor, for 0.12)

Re-enriching a module without a clinical claim now corrects its old empty run in
`verification.json` even when the authored bytes are unchanged. For every check,
`nothing_to_check` is the only skip that can replace a run over those bytes, and only
if both `subjects` and `findings` are zero. An offline skip still leaves the earlier run in place.

## 2026-12-20 — RM509: an unreadable snapshot stops provisioning and reports the failed path (a minor, for 0.12)

Enrichment now reports the operating system's reason when a cache directory cannot be inspected.
It leaves the directory alone and can still use an available live source. Offline, affected rsIDs
stay unresolved without a fresh miss. A failed dbSNP history inspection reaches the currency check.
Drafters, checks and variant hints name the path, as do the commands that need the local snapshot.
Call a `LaneResolver` directly and catch `LaneInspectionError` for this case. Its separate `.inspect`
attribute is gone.

## 2026-12-20 — RM506: enrichment follows a merge into a withdrawn dbSNP target (a minor, for 0.12)

When Ensembl places none of a merged rsID's final targets, enrichment now checks the targets
in dbSNP's unsupported archive. Re-deriving `resolution.csv` gives rs698551 the last GRCh38
placement of rs80176 and marks it `withdrawn`. Both compile modes use that placement and warn.
The target of rs39616 has no recorded GRCh38 placement. Its row stays `not_found` and the
withdrawal now explains why both compile modes refuse it.

## 2026-12-20 — RM558: an obsolete trait's candidate terms are a public field (a minor, for 0.12)

`TraitStatus.consider` lists the CURIEs an obsolete ontology record suggests considering, in the record's
order, beside `replaced_by`, which stays the one recorded successor. `MONDO_0034028` now carries
`consider == ["MONDO_0021001"]` with `replaced_by` empty. The status text already named the candidates
since the patch half; the field lets a consumer read them without parsing it.

## 2026-12-19 — RM557: study population text without an ancestry code draws a warning (a minor, for 0.12)

`validate` and `compile` now warn once per module in both modes when a `studies.csv` row gives
`population` text and leaves `ancestry` empty. `population_without_ancestry` counts those rows
out of all study rows and names up to three by variant and citation. Authors can list several
1000 Genomes superpopulation codes and keep the cohort details in `population`. A cohort outside
all five superpopulations stays uncoded and needs no edit.

## 2026-12-19 — RM529: an rsID answer shows when live dbSNP was unreachable (a minor, for 0.12)

When eutils fails and dbSNP history answers every id, `check_rsids` returns those answers with
`RsidStatus.live_asked=False`. A completed live batch sets it to `True`. Without a live batch the
field defaults to `None`. An outage with gaps in the history answers still raises `IdentifierUnavailable`.

## 2026-12-19 — RM528: variant hints use the placement enrichment selects (a minor, for 0.12)

For an rsID the archive lists as unsupported, `lookup_variant` now uses the newer live dbSNP
placement when available. Offline or during an outage it keeps a usable Ensembl placement
and otherwise reads the archived alleles. `VariantHint.source` and the coordinate offers name
the link that supplied the loci. The rows `enrich` writes are unchanged.

## 2026-12-19 — RM588: an overlay update to a carried resolution miss is no longer called unreachable (a minor, for 0.12)

Since RM507 the manifest carries each on-build `not_found` miss and reverse restores its `resolution.csv` row, but
RM137's reachability check still counted only positioned rows, so an `update` override on such a row read "no
artifact of this module can carry" on both laps. The check now counts the misses the manifest carries, by the same
rule (`_resolution_misses`), over the module's locus rows and its studies' proxies. A miss on another build stays
unreachable.

## 2026-12-19 — RM527: a clinical check with no claim records why it skipped (a minor, for 0.12)

With no `clin_sig` or legacy equivalent in scope, `enrich` now puts `nothing_to_check` in
`verification.json`. Withheld claims still get `unsupported` when none could be asked.
An answered absence still counts as a run. A previous run over unchanged authored bytes
survives either skip, including an old zero-subject result.

## 2026-12-19 — RM523: clinical assertions and comparisons can share a sequence source (a minor, for 0.12)

`assertions --offline --sequence-uri` can use the same local FASTA as `enrich` to ask ClinVar
about a shifted indel at its leftmost spelling. The assertion row keeps its original coordinate.
`enrich_clinical_assertions`, `compare_clin_sig` and `verify_clin_sig` accept `sequences=`.
Without a proxy the two standalone comparisons still ask at the recorded spelling.

## 2026-12-19 — RM513: at a mirrored site with mixed fills, the genotype still filled on both events gets its reason and remedy (a minor, for 0.12)

`rsid_genotype_reads_as_two_events`, at a site where one genotype's fill was narrowed by an authored coordinate
and another's was not, listed the second genotype's spellings and stopped. The sentence now goes on, for each
genotype still filled on both events, with the placement reason the one-genotype sentence gives (no second
source asked, `undecided`, `unplaced`, or placed both) and the same remedy: an authored coordinate row picks
the event. Every phrase the catalogue pinned is unchanged; the one-genotype sentences are byte-identical.

## 2026-12-19 — RM575: ClinVar panel drafts report citation counts by reason (a minor, for 0.12)

`ClinVarDraftResult.withheld` counts method-only links, links over the cap and unusable IDs.
A snapshot without roles leaves the method count unknown. A missing or unreadable table yields
no counts. `unjudged_links` counts the links that remain eligible despite an unknown role.

## 2026-12-19 — RM522: ClinVar citations record a URL only for a download (a minor, for 0.12)

The citations block in `release.json` records null for the URL of a local citations file or
VCV XML release. Each input keeps its SHA-256 whether supplied locally or downloaded.

## 2026-12-19 — RM521: a damaged ClinVar citations table leaves the panel draft usable (a minor, for 0.12)

The optional citation readers raise `ClinVarReferenceUnavailable` when DuckDB or the filesystem
cannot read the table. `draft-panel` keeps `variants.csv`, writes no studies from that table and
warns once with the file and the reason. Rerun the draft after restoring the table to add studies.

## 2026-12-19 — RM531: callers can read the verification notice before reverse (a minor, for 0.12)

`reverse_loss_notice` reports which attestation a reverse would drop and where to re-attest
or close the spec. The reverse logs the same text and returns the output path.

## 2026-12-19 — RM507: strict remembers snapshot and history misses after reverse (a minor, for 0.12)

The compilation manifest records answered misses for unplaced rsIDs the artifact carries.
Reverse restores those resolution rows, so strict gives the same diagnosis on the next lap.
The addition leaves every parquet and artifact digest unchanged.

## 2026-12-19 — RM512: every resolution subject table reports ambiguous rsIDs (a minor, for 0.12)

Validation and compilation now report an ambiguous subject cited by positional rows or study proxies.
One warning names the tables and counts their rows. A positional duplicate label uses the same one-allele
test as a variant. Other ambiguous picks outside `variants.csv` warn in both modes until the 1.0 strict refusal.

## 2026-12-19 — RM511: published ambiguous-rsID warnings agree across a round trip (a minor, for 0.12)

Both ambiguous-rsID warnings point to the enricher's `resolution.csv` for the other labels. The warning
keeps the same wording after reverse, which omits `rsid_alternates`. The strict refusal still gives the
recorded candidates for an ordinary ambiguous pick.

## 2026-12-16 — RM541: cache verify detects damage behind an intact parquet footer (a minor, for 0.12)

`just-dna-enricher cache verify` checks an installed lane against its manifest offline, or against
the Hub listing for the release its pull recorded. It reports every differing or missing file,
including same-size damage in large shards. With `--repair` it moves differing files aside under
dated names and prints the pull command that restores them.

## 2026-12-16 — RM539: validate and compile warn when a variant has no study (a minor, for 0.12)

A module could supply a study for one variant and leave the rest uncited without hearing about
them. Both modes now report `variant_without_study` once, with the number of distinct authored
variants lacking a study and the total checked. A study can name a variant by rsID or position,
including a placement from the injected resolution table. A citation for the whole module still
grounds the module. The warning gives its author the count of those citations separately.

## 2026-12-16 — RM536: a witnessed mirrored indel places positional rows (a minor, for 0.12)

At CFTR rs113993960, both the deletion and the duplication can host `CTT/CTT`. Recompiling with
a resolution table that witnesses the deletion now places the pharm row on `7:117559590 ATCT>A`.
The same rule applies to haplotype alleles and score terms. Validation and compilation name the
choice once per affected table, and newly positioned rows count toward `positional_rows_placed`.

## 2026-12-16 — RM563: enrich names the hand-written authority calls it drops (a minor, for 0.12)

When `enrich` rewrites `clin_sig_authority_calls.csv`, it now warns once if the rewrite drops
rows from authorities outside the concordance pass’s roster. The warning counts rows by authority,
names the affected subjects up to the display limit, and points to an `overrides.csv` row against
`clin_sig_concordance.csv` for the author’s judgement. A scoped run reports only rows it removes.

## 2026-12-16 — RM556: LitVar coverage asks resolved coordinate loci and reports the rest (a minor, for 0.12)

`litvar coverage` now asks for an rsID that `resolution.csv` supplies for an authored
coordinate. On the HFE example, both alleles at `6:26091590:G` join to `rs773443949`, bringing
the roster from 10 to 11 rsIDs. Without that placement the record names the one locus left out.
When every locus lacks an rsID, the command records an `unsupported` skip and explains how
to supply the identifiers. Re-running the check writes the corrected subject count.

## 2026-12-16 — RM559: rsID recovery distinguishes a missing GRCh37 place from an empty dbSNP result (a minor, for 0.12)

`recover_rsid` returns `place_unknown` when the GRCh37 service has no such place. The hint warns the
author to check the coordinate and quotes the service's error when available, including on replay.
A 0.12 answer store still identifies the missing place but has no error text. A failed sequence
check after an empty overlap still returns `none` and says the place could not be checked.

`RsidRecovery.starting_here` lists the dbSNP records at the exact position that did not match the
given alleles, including when another record matched. `hint recover --json` exposes these records
and `service_error` alongside the candidates.

## 2026-12-19 — S219: a cache lane's `terms` is documented as the gate, not the licence (docs only)

`docs/CACHE_SURFACE.md`'s field table said `terms` drives the `declared_use` gate and did not say what `None` there means; a
host serving a lane read it as "no licence". It now says the field gates and names no licence, and that `None` is no statement
about terms (S219, just-dna-registry). The field naming a lane's licence is filed as RM583, a minor proposed.

## 2026-12-16 — RM576: a structural allele a score cannot use is named (a patch, for 0.12)

A term of `model_terms.csv` may state a structural allele that nothing can match: `<DEL>` with no length, a name outside the five
types, or one in the `ref` column. 0.12.0 compiles it without a word, in both modes. `validate` and `compile` now warn, with the
existing code `symbolic_allele_unusable`, and name the term.

- **Nothing is refused or dropped.** The term stays in the artifact, since a score without it is another score. From 1.0 the row is
  a compile refusal, as it is in `haplotypes.csv`. Write the length inside the token (`<DEL:1500>`), or spell the bases out.
- **The LitVar coverage pass reads a term's own effect allele** (and its `alts`), as it does for the other tables. Until now it knew
  a term's locus and not its allele, so a locus could reach the allele tier only through `resolution.csv`.

## 2026-12-16 — RM573: a leftover Open Targets row is named (a patch, for 0.12)

Take a variant out of a module and its rows stay in `locus_to_gene.csv`, `colocalisations.csv` and `consequences.csv`, often
hundreds of them: `opentargets enrich` keeps what it did not ask about. Nothing said so, and the rows shipped in the parquet.
`validate` and `compile` now warn, once per table, with the number of rows and the variants they are about.

- **It is one more arm of `derived_row_orphan`**, so there is no new code: `warnings_summary` counts up to three more on a module
  that has such rows. It is a warning in both modes and refuses nothing. A module without such rows compiles as before.
- **Rows about a study's LD proxy are named too**, since the pass no longer asks about proxies (RM572). A module with a proxy that
  was enriched before this patch will see it. Deleting the rows is the remedy, and the next run then states the tables' release.
- It withholds while a table that names variants has a row that did not load, like every other arm (RM564).

## 2026-12-16 — RM572: the frequency, ClinVar and Open Targets passes ask about the module's own variants only (a patch, for 0.12)

`frequencies`, `assertions` and `opentargets enrich` took their alleles from every row of `resolution.csv`. A hand-placed row
whose variant no table names any more, which `enrich` now keeps (RM569), was therefore asked about on every run and got fact
rows nothing in the module uses. The three passes now leave such a row out, by the rule the validator uses: a row is the
module's when a table names its `variant_key` or its `rsid`.

- **`opentargets enrich` no longer asks about a study's LD proxy** (`studies.csv` `proxy_rsid`). The other two never did. A
  first run on a module with a proxy writes no Open Targets rows about it.
- **`opentargets enrich` now refuses an invalid `pharm_variants.csv`, `haplotypes.csv`, `heteroplasmy.csv` or
  `model_terms.csv`**, with `OpenTargetsError`, as the other two passes do with their own.
- **No row already written is removed.** The validator names leftovers, in the Open Targets tables too since RM573 (above).
- **Re-running `opentargets enrich` on a module that already has rows about its LD proxy, or about a hand-placed variant no
  table names, blanks that table's `dataset` in the licence table.** No later run answers those rows, so their release is
  unknown, and one such row withholds the table's label (RM373). Delete the rows from `locus_to_gene.csv`,
  `colocalisations.csv` and `consequences.csv`, and the next run states the release again.
- A Catalog score term named by the rsID of an LD proxy is now placed through the proxy's row in the frequency pass. Before,
  that row was out of its reach.
- While a `variants.csv` row does not load, or no table names any variant, the passes ask about every row but a proxy's, as
  before.

No field, vocabulary member or warning code was added, and a compile reads nothing new.

## 2026-12-16 — RM569: `enrich` keeps a hand-placed row of a variant no table names, and names every row it drops (a patch, for 0.12)

A recorded `resolution.csv` row for a variant no table in the module names was left out of the next table `enrich` wrote,
a `source=manual` one included, and nothing said so (S212, just-module-creator). Now, on a plain run, `--rederive` and
`--rederive-subject` alike:

- **A `source=manual` row stays**, every cell as recorded. The run says so each time it writes ("Kept in
  resolution.csv: ..."), and no run removes one: delete it yourself if its variant is gone for good.
- **Every other such row is dropped, as before, and the run names it** ("Left out of resolution.csv: ...").
- A row filed under a key its variant no longer has in the module (a coordinate key, where a table now authors the rsID)
  is dropped, a `manual` one included, and named with its locus and the present key, since two placements of one variant
  could disagree.

The kept row enters no check, count, minted id or licence row of the run, so a `strict` run never refuses over it. The
validator's orphan warning keeps its code and its pinned phrase, "no table in this module names"; **its second sentence
changed**, because it told an author to copy a `manual` row out first. **A re-enrich can now leave a module with a
`resolution.csv` row, and a `manifest.derived` hash, that it would have lost before.** No field, vocabulary member or
warning code was added, and a module with no such row is written byte for byte as before.
## 2026-12-16 — S213 to S215: the refusal of a bound score with no terms has a published phrase (docs and a test only)

A host that validates before it enriches can now tell a bound PGS score whose terms are not fetched yet from any other error: the
phrase `needs catalog_score_terms.csv rows` is contract, in COMPILER.md under *The refusal the PGS terms pass clears*. It is what
0.12.0 already says, in both modes. When every error carries it, nothing else that was checked is wrong (S213, just-dna-registry).
Filed from the same round: RM574, a limit on materializing a large Catalog score and on asking gnomAD about its terms (S214), and
RM575, the `withheld` counts on `ClinVarDraftResult` (S215).

## 2026-12-16 — RM549: the compiler reference states both limits of a reverse-only copy's rsID record (docs only)

COMPILER.md § reverse now says that a `live` dbSNP answer which reverse left out is judged again offline from the
dbSNP history snapshot, so that run may warn where the online run did not. The pm accepted it and the edge
already documented there as limits of the reverse path. No code, artifact or digest moved.

## 2026-12-16 — `v0.12.0`: format, compiler, enricher 0.12.0 (a minor, the `0.12` branch)

**Cut on 2026-12-16** from `cut/0.12`, after main's patches through RM565 were merged in.

**Re-cut on 2026-12-20 under D22** at `62f9664e`, with the 26 items built on the `0.13` branch and the patches built
on `main` after the first cut (their entries above say "for 0.12"), and **published** to PyPI the same day, all three
packages, tagged `v0.12.0` on `62f9664e`. The release record's re-cut half adds two warnings on seven reference modules
(RM539, RM557); the sentence below on warnings is the first cut's measurement.

- **Versions and floors (one number per cut):** format 0.12.0, compiler 0.12.0, enricher 0.12.0; floors compiler `just-dna-format>=0.12.0`, enricher `just-dna-format>=0.12.0`, enricher `just-dna-compiler>=0.12.0`, enricher `just-dna-compiler[compat]>=0.12.0`. No third-party floor moved. PyPI's latest at the cut is 0.11.0 for all three.
- **A module can carry a published prediction model (RM542; the person's D4, D17, D18).** A local model is authored in
  `model_terms.csv` with its classes in `meta.csv`; a bound one is a `pgs.csv` row whose PGS Catalog terms `enrich`
  materializes. Two reference examples: `metaprs_cad` (one additive score by both routes) and `hirisplex` (eye colour,
  hair colour and hair shade, three multinomial models with intercepts).
- **Old-reader breaks: raise the format floor first.** New closed-vocabulary members, eleven of them warning codes, each
  listed by a test against `v0.11.0`; [INTEGRATION_0_12 § 1](history/INTEGRATION_0_12.md#old-reader-breaks) has the table. A
  0.11 manifest reader refuses a `compilation.warnings_summary` naming one of the new codes and ignores the new
  `scoring` block: checked with the published 0.11.0 format, which reads `hirisplex` and refuses `metaprs_cad`, the
  one reference module that writes a new code.
- **The release record** (`RELEASE_RECORDS["0.12.0"]`, measured at the cut against the published 0.11.0 wheels, polars
  2.2.0 and Python 3.14.8 on both sides): on the 22 reference modules both releases compile, no `content_signature`
  and no warning moved. `artifact.digest` moved on 21 through the parquet schema: two fields in the placement structs
  (RM547) and six columns in `meta.parquet` (RM542). One value is corrected, `meta.parquet`'s `members_key`, on three
  modules (RM543). The manifest gains `scoring`. `metaprs_cad` and `hirisplex` are unmeasured, since 0.11.0 compiles
  neither.
- **The derivation record** (`DERIVATION_RECORDS["0.12.0"]`): `needs_rederive("0.11.0", "0.12.0", table)` is
  `True` for `resolution.csv` (RM504, RM515, RM525, RM546), `sources.csv` (RM515, RM534), and `clinical_assertions.csv`,
  `clin_sig_concordance.csv` and `clin_sig_authority_calls.csv` (RM518, as round 1's C1 corrected it); `False`
  elsewhere ([INTEGRATION_0_12 § 1](history/INTEGRATION_0_12.md#what-a-recompile-and-a-re-derive-move)). RM495 and RM517
  change drafts, which are authored: a re-draft appends and never removes a study row an earlier draft wrote.
- **Every key is normalized before it is compared or hashed (RM543; the person's D5, D6, D9).** One keying layer,
  `just_dna_format.keys`, builds every key from normalized types (a gene's case, an unphased genotype's order, a
  number's form, a vocabulary's separator, an rsID's case, a CURIE's form, free text's case and spacing), and a
  raw value reaching a key is a static type error that CI's new key type gate refuses before the tests. `meta.csv`'s
  `members_key` and member matcher, the duplicate checks, every sidecar's `merge_key`, the overlay's match and the
  enricher's answered sets, `sources.csv`'s merge and a re-draft's sameness all key that way. `content_signature`
  hashes a drug lower-case: all 22 reference signatures unchanged, a module spelled otherwise moves (a corrected
  derivation). `meta.parquet`'s stamped `members_key` is now canonical. A table new in 0.8 or later refuses a spelling-only duplicate; an older one warns,
  `duplicate_row_by_spelling`, and `strict` refuses it from 1.0 (D9). A walked test feeds every model's key columns
  two spellings of one value. [INTEGRATION_0_12 § 1](history/INTEGRATION_0_12.md#what-a-recompile-and-a-re-derive-move).
- **Reviews:** the consumers' preview (just-module-creator and the registry, 24 h box) found nothing. Review round 1
  ran on f809ff6f and round 2, the last, on a84bd3ab; in each, 2 of 4 readers answered (Opus and Sol; both Cursor
  legs refused to run headless). Round 1's blockers O1 and C1 and round 2's K1 are built, and so is K2 (the NCBI
  key kept out of httpx's request log); their entries are the "review round" ones below. The rest of both rounds'
  findings are filed for 0.13 or parked (Known issues).
- **Known issues** ([INTEGRATION_0_12 § 4](history/INTEGRATION_0_12.md#4-known-issues)), each carried by an `RMn`: from round 1,
  RM521, RM522, RM523 and RM527 (0.13) and RM524 (parked); from round 2, RM528 and RM529 (0.13) and RM530 (parked); carried
  from 0.11, RM506, RM507, RM509, RM511, RM512 and RM513 (0.13), and RM510, RM388 and RM390 (parked); filed since,
  RM531, RM533's rows half, RM536 and RM539 (0.13), and RM545, RM549, RM551 and RM552.
- **Residuals:** each shipped item's are in [ROADMAP_HISTORY § The 0.12 minor](ROADMAP_HISTORY.md#the-012-minor), every
  one a filed `RMn`. Left half-built and still open: RM533's drafted rows, RM558's and RM559's second repairs, and
  RM566's public per-page iterator.
- **Gates at the cut:** the full suite, format, key types and the strict docs build green on cc262784 (10438 passed, 157
  skipped; the commits after it change documents only); the 30 network gates green on d9777ab1 (`test_prerelease_gates.py`,
  every lane with a repository published); the release sweep green on cc262784, with no digest moved since the record was
  measured. CI runs on the merge into `main`.

## 2026-12-15 — RM550: a reused output directory no longer ships a table the spec dropped (a patch, for 0.12)

`compile_module` wrote into an existing directory without clearing it, and `build_artifact` hashes every artifact parquet
it finds there. A table removed from the spec therefore stayed in the manifest, in `artifact.digest` and in what
`reverse_module` gave back, so one spec had two digests depending on what the folder held. The compile now removes its own
parquet names from the directory first, below every refusal, and touches no other file. An artifact compiled into a clean
directory does not change. Any release before this one can have written such a leftover.

## 2026-12-15 — RM542: a module carries a published prediction model (a minor, for 0.12)

Two routes, both data the consumer evaluates. A **local** model is authored in `model_terms.csv`, one row per term
(a counted allele's coefficient, or a class's constant), with its outcome in `meta.csv` (`link` `identity` or
`multinomial_logit`); `draft-model-terms` drafts one from a paper's supplement and leaves a stub wherever the strand
cannot be decided. A **bound** model is a `pgs.csv` row with a `model` handle: `enrich` materializes the PGS Catalog's
harmonized terms into `catalog_score_terms.csv` with the score's licence, the author pins their `jdf1` fingerprint in
`scoring_digest`, and authored terms edit the base without replacing it. A score whose rows cannot all be represented
is refused with its reason, and a failed re-derivation keeps the previous rows. `score_references.csv` holds a paper's
published distribution, withheld from a score an edit altered; an eligible additive score also gets an analytic mean
and SD. The manifest gains the optional block `scoring`. Two counted alleles at one site are two terms (RM553), and
the weight-label and count lines repeat on every lap (RM554). `reference_examples/metaprs_cad/` carries one published
score by both routes, and `reference_examples/hirisplex/` three multinomial models with intercepts.

## 2026-12-14 — RM547: a reverse-only copy replays a dated dbSNP withdrawal offline (a minor, for 0.12)

The parquets' resolution loci now carry `rsid_status` and `fetched_at`, and `reverse_module` writes them back
into `resolution.csv`, so a module held only as an artifact replays RM546's `rsid_retracted_but_placed` offline
with the same date and release. A non-`live` status (`merged`, `absent`, a withdrawal) keeps its locus in the
parquet; a `live` status or a fetch date alone does not, so a routine enrichment does not move a placement the
row's own cells rebuild. Both columns stay outside `content_signature` and `resolution_signature`. The
`resolution_loci` and `proxy_loci` structs gain the two fields, so a recompile moves `artifact.digest`.

## 2026-12-14 — RM548: a placed withdrawal is no longer told to record a merge target (a minor, for 0.12)

`ResolutionRow.placed_at_merge_target` is true for a placed merge and for a withdrawn rsID Ensembl still
places (RM546), and its docstring now says it is the placement half only. The new `placed_withdrawal`
names the withdrawal reading. The licence and release callers need only the placement half and keep it.
The strict refusal for an ambiguous row is the one caller that must tell the two apart: a placed
withdrawal is now told to set `status=resolved` to accept the placement, where it used to be asked for a
verified target in `rsid_current` that a withdrawn id does not have.

## 2026-12-14 — RM546: a retracted rsID keeps its Ensembl placement and warns offline (a minor, for 0.12)

Enrichment records the withdrawal, its date and its dbSNP history release beside Ensembl's coordinate in
`resolution.csv`. Lookup, enrichment, validate and compile report `rsid_retracted_but_placed` once per id.
Both compile modes accept a placed withdrawal, including one recorded by hand. An unplaced withdrawal still
refuses. Offline runs replay the row. An online re-derivation that finds dbSNP placing the id again records it live.

## 2026-12-12 — 0.12 review round 2, K1: a recorded live dbSNP answer survives an unanswered check (a minor, for 0.12)

If dbSNP previously placed an rsID its archive lists as unsupported, a merge or re-derivation
keeps its recorded rows and their licence attribution during an eutils outage, offline, or with
rsID verification off. This also covers a live dbSNP answer that placed the id off the primary
assembly and left Ensembl's coordinate on the row. If a later live check confirms the withdrawal,
the archived alleles and withdrawal status replace the live placement together. When live dbSNP
places an id the archive says was merged, lookup returns the live status and reports the historical merge. The
`rsid_currency_disagrees` warning says it too: an offline run that has no recorded live answer has only the
historical one.

## 2026-12-15 — S212: the `resolution.csv` orphan warning no longer says that no run removes such rows (text only, on `main`)

The warning told an author to delete rows for variants no table names, because "`enrich` keeps a row it is not asked
about, so no run removes them". That was false: a plain `enrich` leaves them out of the table it writes, hand-placed
`source=manual` rows included, and says nothing. The warning now says so, and says to copy out a `manual` row worth keeping,
since no source gives it back; ENRICHING.md says the same. **A caller matching "Delete those rows" or "no run removes
them" must move to the pinned phrase, "no table in this module names".** Whether `enrich` should report what it drops, and
keep a `manual` row, is RM569.

## 2026-12-15 — RM565: one refused row no longer makes `validate` call other things missing (a patch)

`validate` runs its checks over the rows that loaded, so with one row of a table refused it also reported findings that
were false of the module as written: a `meta.csv` selector "almost always a typo", a star allele never defined, two
haplotype definitions identical, a genotype gap, bins with no grounding, a paper nothing cites, a licence row no table
uses, an overlay correction no artifact can carry, "no resolution.csv" beside a `resolution.csv` with a bad row, and
under `strict` a refusal of the variants that table places. Each now withholds while a table it looks in has a row that
did not load, as RM564 did for the orphan findings. What was found in the loaded rows is still reported, and the load
error stands. No new code and no new text; a module that loads whole is untouched, and so is a compile. On 0.12, RM542's
prediction-model checks wait in the same way while any of the model's five tables has a refused row; before, one bad row
made them report a missing reference class or missing Catalog terms.

## 2026-12-15 — S211: `describe_table` no longer names a checker on a table that checker does not read (text only, on `main`)

`redundancy_bearing` on a column of `hints.describe_table` (and `just-dna-compiler describe`) named the column's checker on every
table, so `heteroplasmy.csv`'s `clin_sig` read as compared with ClinVar while `inspect_rows` said nothing compares it.
Both now take the sentence from one helper: where the checker does not read the table, the entry says so, and that a run
with no finding is not agreement; for `doi` both add the one question still asked, whether a DOI cited with `pmid=NONE`
exists. It stays a non-empty string, so a caller that tests it for truth is unaffected; one that
matches the checker's name as the whole value is not. What a provider may fill does not change.

## 2026-12-15 — RM562, repair 1: `append_partial_rows` says it compares no cells (text only, for 0.12)

The draft module's docstring promised `differs` when incoming cells disagree, and `append_partial_rows` said it kept
`append_rows`' promises. It never reports `differs`: a partial whose `match_on` signature is already covered, by the file or
by an earlier partial of the same batch, is `already_present` with its cells unread (S207: CIViC VHL, 218 evidence items).
Both docstrings now say so. Nothing computed moves; counting a batch's repeats apart, and the CIViC provider keeping every
evidence item, are RM562's 0.13 half.

## 2026-12-15 — RM561, repairs 1 and 2: the MITOMAP-miss note names the builder of the lane, and `cache status` its label (a patch, for 0.12)

The MITOMAP-miss drafter's note on indel rows said to rebuild the lane "if yours predates 2026-09-27", and the date was the
wrong test: a lane kept from before the event join was built that very day, by 0.7.2 (S206). The note now reads the
lane's `release.json` and says which builder made it and when: 0.7.3 or later compares events and needs nothing; earlier
compared spellings and is told to rebuild; a lane naming no builder is said to be unknown. `cache status` printed a blank
release for `mitomap_miss`, whose builder records its two parents and no `dataset`; it now prints the pair,
`mitomap_<date>+clinvar_<date>`, the label the drafter already writes on the licence row. A `built_at` field on
`LaneStatus` is RM561's minor half, in 0.13.

## 2026-12-15 — RM560, repair 2: a check over an edited draft says its count includes the drafter's copies (a patch, for 0.12)

A module drafted from a source skips that source's check while every checked cell is still as drafted. One edited cell
runs the check over every row, and the rows nobody touched were then counted as compared, against the release they
were copied from (S205: ClinPGx, 261 compared for one moved cell). The ClinVar, ClinPGx and CPIC checks now add a sentence
to their `verification.json` record's `detail` in exactly that case (the licence row names the release the check read,
and the drafter's digest has moved): the count includes rows still as drafted, and how many is not recorded. Only
`detail` moves, and only for such modules. Counting the copies, and skipping them, is RM560's repair 1, in 0.13.

## 2026-12-15 — RM566, repair 1: `enrich_expression` reads an interval page by page and stops at the cap (a patch, for 0.12)

The expression pass collected every page of a gene's interval before it filtered by `min_score` and compared the rows with
`max_rows`, so a gene over the cap cost the whole query and gigabytes of memory before it was refused (S210: 8.9 GB and
climbing two minutes in). It now handles each page as it arrives, holds only the rows it keeps, and refuses at the page that
passes the cap. What is refused is unchanged: the cap counts rows after `min_score` and after what the file already
records. **The message changed:** a refusal says "at least N rows would be written", since the rest was not counted.
An injected client that has only `score_interval` still works, as one page. `connect` now documents that its `gate` is how a
caller stops a query between pages. `score_interval` is unchanged and still holds everything; a public per-page form is
RM566's minor half.

## 2026-12-15 — RM559, repair 1: a `none` from `recover_rsid` says when GRCh37 has no such place (a patch, for 0.12)

Ensembl's GRCh37 service answers 400 for a contig it lacks and for a position past a contig's end, and
`variants_at` reads that as `[]`, so `recover_rsid` said "GRCh37 dbSNP records nothing here" for `chrM:3243` and
`2:999999999`, the same words as for a real empty position (S204). Where no record overlaps the position it now asks the
service for the base there, and the text has three readings: no such place, with no claim about dbSNP; a real place where
dbSNP records nothing (`1:122000000`, unchanged); and a place that could not be checked, which claims neither. For
`chrM` and `M` it adds that hg19's `chrM` is NC_001807, not GRCh37's `MT` (NC_012920). **Behaviour change:** an empty
answer costs one more paced request, kept in the answer store like the first. The outcome stays `none`; the distinct
`place_unknown` is RM559's minor half, in 0.13.

## 2026-12-15 — RM564: a row that fails to load is no longer reported as a variant the module dropped (a patch, for 0.12)

One mistyped cell in `variants.csv` rejects its row, and `validate` then read the table as whole: the variant's rows in
`resolution.csv`, the fact sidecars and `studies.csv` were reported as orphans, and the `resolution.csv` line said
"Delete those rows" (S209). An author who followed it lost the placement, and a `source=manual` one is not re-derived.
The orphan findings (`derived_row_orphan` in every arm, `study_variant_orphan`) now withhold while any row of a table
they read the module's subjects from did not load; before, only a table that loaded no row at all withheld. The
resolution arm also reads `studies.csv`, whose LD proxies it knows. The load error is still reported, and a real
orphan is named again once it is fixed. `validate` only: a compile stops at the load error. No new code, no new text.

## 2026-12-15 — S208: `ClinSigAuthorityCallRow.authority` no longer offers `manual` (text only, on `main`)

The field's description listed `clinvar|pubmind|manual`, but nothing writes `manual`, and every enrich run that
compares rewrites `clin_sig_authority_calls.csv` and `clin_sig_concordance.csv` whole, so a hand row, or a hand
edit of `opposed`, was gone after the next run without a word. The description now lists the two authorities the
concordance pass writes, says a hand row does not survive, and points the author's judgement to `overrides.csv`
against `clin_sig_concordance.csv`. A test pins the listed set to the enricher's `AUTHORITY_ORDER`. The vocabulary
stays open and unvalidated, so a module carrying `manual` still loads. Nothing computed moves. That the run drops such a row without a word is RM563, a minor.

## 2026-12-15 — RM558, repair 1: an obsolete trait term names the terms its record suggests (a patch, for 0.12)

`TraitStatus` built `replaced_by` from OLS4's `term_replaced_by` alone, so an obsolete term whose record names terms
to consider instead (OBO `consider`) said "is obsolete with no replacement recorded", the same words as a record that
names nothing (S203). The OLS4 lookup now reads `annotation.consider` into a private field, and the status text adds
"the record suggests considering MONDO_0021001 (a candidate to review, not a successor)". `replaced_by` is unchanged
and never takes a `consider` term: a candidate is not a successor. The public `consider` field is RM558's minor half,
in 0.13. Measured on OLS4's records for `MONDO_0034028` (consider, no replacement) and `MONDO_0010582` (neither).

## 2026-12-13 — RM540: the ClinGen dosage pass adds no row when only the export's date moved (a patch, for 0.12)

`enrich_dosage_sensitivity` labels each row with the curation list's date line (`clingen_dosage_12 Dec,2026`) and
skipped a gene only when a row carried this run's label. ClinGen regenerates the file on a schedule, so a module
re-enriched over N exports carried N identical rows per curated gene (S196). A gene whose newest ClinGen row, by the date
its label states and never by string order, has the same `haploinsufficiency` and `triplosensitivity` as this run's file
now gets no new row; its row and label stand. A changed rating still adds a row, and so do ratings that return to an
earlier value. A gene with any ClinGen row whose label states no date (the bare `clingen_dosage`) is written as before.
The `dosage` command's count line now reads `genes with a new row: N` (it read `genes curated:`, which a re-run
made look like "ClinGen curates none of these").
Rows already duplicated stay, since a re-run never shortens a table. Deleting the older duplicates by hand (an older
`clingen_dosage_<date>` label, the same two ratings as the gene's newest row) stops the growth, but leaves the ClinGen
licence row's `dataset` blank, as RM373 wrote it while the table held two releases, until a run adds a ClinGen row. To
relabel it at once, delete every ClinGen dosage row (`source` `clingen`) and re-run the pass; this also drops the rows
that recorded an earlier, different rating. Both measured on a hand-built duplicate module.

## 2026-12-12 — RM538: `alleles.event_profile` drops VCF's `*` and withholds on `.` (a patch, for 0.12)

`event_profile` counted VCF's `*` (allele unobservable under an overlapping deletion) and `.` (a missing call) as
one-base alleles. `ALT=AG,*` is ordinary joint-caller output, and `["AGAG", "AG", "*"]` returned `{1, 2, 4}` where
`["AGAG", "AG"]` returns `{0, 2}`, so a consumer comparing profiles read one deletion as two events. `*` is now dropped
before reduction, as `hosting_verdict` drops it (RM59); `.` beside other members is an allele nobody called, so the
profile withholds (`None`). A profile over bases is unchanged.

## 2026-12-12 — RM537: `alleles.event_profile` withholds on a symbolic allele (a patch)

`event_profile` counted a symbolic token's characters as an allele's length: `["<DEL:3>", "CTT"]` returned `{3, 7}`, so a
consumer comparing profiles read a three-base deletion written symbolically as a confidently different variant from the
same deletion in bases (found by the RM533 probe on CFTR F508del). It now returns `None`, *cannot say*, when any member is
shaped `<…>`, as `hosting_verdict` already withholds (RM5). A profile over bases is unchanged. A consumer must treat
`None` on either side of a comparison as *cannot say*: in Python `None != frozenset(...)` is `True`, and the docstring,
SCHEMAS.md and CONSUMING.md now say so. VCF's `*` and `.` are still counted as one base; that is RM538, proposed.

## 2026-12-12 — RM535: `hints.inspect_rows` refuses a blank defaulted cell, as the compile does (a patch)

`inspect_rows` (the lint behind `hint` and the authoring plugin's `lint_rows`) dropped an empty cell before validating
the row, so the model's default filled it, while the compile's loader keeps the cell as `None`. A defaulted column whose
type is not optional (`measure_kind`, `unresolved`) therefore linted clean and failed the compile: 0 errors against 9 on
FMR1's `repeat_alleles.csv` with those cells blank (S195). Both now read a cell through one normaliser, the loader's
(stripped, empty → `None`), so the lint reports the same `(line, column)` errors the compile does. The lint only
refuses more; nothing a compile accepted changes. `draft`'s partial rows keep validating by omission.

## 2026-12-12 — RM534: a second `gene_metrics` pass no longer records ClinGen at its own layer (a patch)

The gnomAD constraint pass recorded a licence row for every source in `gene_metrics.csv`, the whole merged table. After
ClinGen's dosage pass had merged its rows in, a second run of the gnomAD pass added `clingen` at layer
`gene_metrics`, a source it never consulted, so which licence rows a module carried depended on how many times the
tools ran (S194). The pass now labels gnomAD's rows only, all of them in the table, so the label still describes the
committed table (RM373). **A module that already carries the stray row keeps it**, since a merge never retires a licence
row: delete the `clingen`/`gene_metrics` row from `sources.csv` (ClinGen's own row is the one at layer `annotation`)
and re-run, or delete the sidecar and re-run.

## 2026-12-12 — RM533, the warning half: the ClinPGx symbolic skip names its rsIDs and says "a deletion" (a patch, for 0.12)

`draft_from_clinpgx` skips a genotype ClinPGx spells with `del`/`ins`/`dup` and no length, and the line said only
"N annotation(s) skipped: naming a structural allele (del/ins/dup)". F508del's 14 carrier rows (`CTT/del`, `del/del`)
went that way with nothing saying whose (S193). The line now names the kind and the rsIDs, commonest first, ten named
and the rest counted: *"14 annotation(s) skipped: naming a deletion whose length ClinPGx does not state
(rs113993960 ×14)"*. The rows are still skipped; drafting them is RM533's other half, for a later minor. A host that
matched the old phrase "structural allele" must match the new one.

## 2026-12-12 — RM532: `recover_rsid`'s `none` note names the record that starts at the position, and a strand flip (a patch, for 0.12)

When the alleles given miss, the `none` note used to say "N dbSNP record(s) overlap the position, none starting at it"
and advise a neighbouring anchor, SNVs included. HFE C282Y asked on the other strand (`C>T` at GRCh37 6:26093141)
was sent one base right, where a different variant answers (S192). The note now names a record that starts at the
position with its alleles (`rs1800562 starts here as G/A; the alleles given were C/T.`), and says the given alleles are
its other strand where `strand_flip_explains` establishes it, withheld where an allele cannot be complemented or both
readings fit. "None starting at it" is said only where no record starts there, and the anchor advice stays for an
indel given or for that case. The outcome stays `none`. Text only: no field, no outcome moves.

## 2026-12-12 — S191: the frequency and clinical-assertion keys say they are not the weights key, and name the join (text only, on `main`)

`FrequencyRow.variant_key` and `ClinicalAssertionRow.variant_key` said they matched "the post-expansion weights key".
They do not, for most rows: each is the allele's own key, minted from its coordinate with no rsID (the VRS id for a
GRCh38 single-base substitution, else `chrom:start:ref:alt`), while a weights row authored by rsID keeps the rsID. On
`hfe_hemochromatosis` 2 of 16 frequency alleles matched. Both descriptions, SCHEMAS.md and the frequency pass's
docstring now name the join: `chrom`, `start`, `ref` and `alt` against one member of weights' `alts`, which matches all
16, or for frequencies `vrs_id` where both carry one. `GwasEffectRow.variant_key`, which claimed to be
coordinate-derived, is the module row's own key; its description now says so, and that `rsid` joins the weights rows
an expanded rsID re-keyed. Nothing computed or stored moves.

## 2026-12-12 — RM526, second half: the NCBI key stays out of httpx's request log and quoted error bodies (a patch, for 0.12)

The enricher now puts a redacting filter on httpx's and httpcore's loggers, so httpx's own `HTTP Request: GET <url>`
line reads `api_key=REDACTED` at INFO and DEBUG; a host no longer has to raise that logger to keep the key out of its
logs. A body NCBI answers with (a 200 `{"error": …}` envelope, a 410 page) is scrubbed of the key before it is quoted
into an error, so the key no longer reaches `rsid_unanswered`'s detail or `verification.json`, and a transport failure
whose text quotes the URL is scrubbed before the retry policy logs it. Found by 0.12's review round 2 (K2).

## 2026-12-11 — 0.12 review round 1, O1: dbSNP history gives the same withdrawal in lookup and enrichment (a minor, for 0.12)

An rsID listed as unsupported now gets the same archived resolution row even when Ensembl places
it or eutils is unreachable. If neither dbSNP source can answer, a re-derivation keeps the
recorded withdrawal. A newer live dbSNP placement wins and the warning names both answers. A
placement-less live record names the history release checked or gives the command to install the
lane. Best-effort enrichment reports a withdrawal found only in a meta-table member. A re-derivation
that reads no history lane, and gets no decisive dbSNP answer, keeps a recorded withdrawal and says
how to install the lane. A live dbSNP record that places the id off the GRCh38 primary assembly
leaves Ensembl's placement in place.

## 2026-12-11 — 0.12 review round 1, C1: ClinVar checks distinguish withheld questions from answered absences (a minor, for 0.12)

The clin_sig result and CLI count values ClinVar was asked about separately from values the run
could not place, and give the reason for withholding them. The verification denominator includes
answered absences. A run that could ask nothing records a skip, so a previous finding over the same
authored bytes survives. Concordance uses the subjects each authority actually checked. A ClinVar
call can read `unchecked` on a subject that PubMind answered even when ClinVar answered other subjects.

When a panel draft keeps citations with unknown roles, it reads the citations build's XML digest
before suggesting a rebuild. If the build used the VCV XML, the warning says those links had no role
in that XML. The eligible study rows stay the same.

## 2026-12-10 — RM519: the resolution pass declares dbSNP's history lane as a licence-row source (a minor, for 0.12)

`DerivedProducer.release_lanes` for `resolution.csv` now names `(dbsnp, dbsnp_history)`, and the stopgap
exemption RM515 added to `LANES_READ_WITHOUT_A_LICENCE_ROW` is gone. The registry now states what the code already
did: a row the lane placed, or a placed merge, writes the `dbsnp` licence row with the lane's release. A verdict
cell alone (the lane's `rsid_status` on a row another source placed) still writes none, because the compiler would
call such a row unused. No behaviour moves.

## 2026-12-10 — RM495: ClinVar drafts leave method-only citations out of studies.csv (a minor, for 0.12)

`draft-panel` spends its citation cap on papers still eligible as evidence after reading ClinVar’s
assertion-method roles. It counts excluded links and unanswered roles, and names panel variants
that still need a study after the draft. A study added by hand counts on the next run. Older
snapshots keep their previous rows and the draft gives the command to rebuild their citation roles.

## 2026-12-10 — RM517: unmatched panel genes follow the stated significance filter (a minor, for 0.12)

A requested gene stays in `genes_unmatched` until a row in `variants.csv` names it under the panel’s
significance filter. A matching legacy ClinVar flag counts when the cell is blank. An empty filter
accepts any named row. The compiler applies the same test to `panel_unmatched_has_rows` and prints
the filter alongside the genes that meet it. Rerunning the draft refreshes the block.

## 2026-12-10 — RM495: ClinVar citation links carry the submitter's assertion-method role (a minor, for 0.12)

The ClinVar citations parquet now records whether a paper appears only as an assertion method for
that variation, both as a method and elsewhere, or only elsewhere in the VCV XML. Trait citations
are excluded. A missing XML release or a link absent from that release leaves the role null.
`clinvar citations` accepts a local XML file or downloads one. A cache rebuild fetches it and records
its provenance and the role counts alongside the citations. An XML that parses but holds no record is refused rather than
written as a release that answered nothing. Readers can query older caches and get
an unanswered role for every link. Drafting still uses citation breadth.

## 2026-12-10 — RM515: a placement-less rsID can be identified as withdrawn in either mode (a minor, for 0.12)

When dbSNP serves an rsID without a placement, the currency check consults the installed
`dbsnp_history` snapshot. For rs2152382691, build 157 supplies the same withdrawn resolution row
online and offline. Without a matching unsupported record, the id stays live with a
`rsid_served_without_placement` warning. Variant lookup also reports history offline and shows both
sources when eutils and the snapshot disagree.

## 2026-12-10 — RM516: hosts can map GRCh38 RefSeq accessions with the format package (a minor, for 0.12)

`just_dna_format.vrs.REFSEQ_GRCh38` maps a versioned RefSeq primary accession to its chromosome,
including the mitochondrial accession. Hosts can now accept the same contig names as the enricher's
FASTA reader by importing the table from the format package alone.

## 2026-12-10 — RM489: curators can list Ensembl variants in a GRCh38 window (a minor, for 0.12)

The enricher’s `resolver.variants_in_region` reads an inclusive window from a local Ensembl reference.
A curator can pass a gene’s MANE span and get a row for each nucleotide ALT whose trimmed start
falls in the span, including alleles whose stored anchor precedes it.
The reader returns up to 10,000 rows by default, ordered by start, id and ALT. Its `truncated` flag
tells the caller whether the window holds more.

## 2026-12-10 — RM514: offline enrichment reads the dbSNP history snapshot a host supplies (a minor, for 0.12)

A host can pass its snapshot directory to `enrich(dbsnp_history_cache=...)` or use
`--dbsnp-history-cache DIR` on the `enrich` command. An explicit path is the only directory searched.
If it is empty, a re-derivation keeps the recorded rows for rsIDs it would have asked about. With the
path omitted or set to `None`, enrichment uses `JUST_DNA_DBSNP_HISTORY_CACHE` or the cache base as before.

## 2026-12-11 — RM526: the NCBI key no longer appears in printed eutils settings or error text (a patch, for 0.12)

`EutilsSettings` leaves `api_key` out of its `repr`, and a failed E-utilities request's error, retry warning and
recorded finding now read `api_key=REDACTED` where they quoted the request URL with the key in it. The key is still
sent. httpx's own INFO request line still quotes the URL as sent; a host that logs `httpx` at INFO should raise that
logger to WARNING.

## 2026-12-11 — RM525: offline sequence reads stay local with an injected proxy (a patch, for 0.12)

An offline run given an online FASTA proxy now reads only the contigs the file binds, even when the
proxy is a subclass or another run has already wrapped it. The offline view has its own read cache,
so an interval previously answered by seqrepo is withheld and the original run can keep reading online.
The PGx drafter and its CLI pass the offline flag through to the sequence reader.

## 2026-12-10 — RM518: a right-shifted indel is asked of ClinVar at its leftmost spelling (a patch, for 0.12, a declared corrected derivation)

S189: CFTR F508del authored as `7:117559591 TCTT>T` was asked of ClinVar at that spelling, found nothing, and an
authored `benign` drew no conflict with ClinVar's four-star pathogenic `7:117559590 ATCT>A`. Now `enrich()`'s clin_sig
cross-check and `enrich_clinical_assertions` ask a row whose `left_aligned` is `false` at its leftmost spelling, read
with the run's sequence source; authored cells and the written rows' coordinates stay as authored. With no readable
sequence such a row is not asked: warned in both modes, never counted as compared, and no `clinical_assertions.csv`
row is written for it. The `clinical_significance` record's `detail` now names the values that were not compared,
by reason. **A corrected derivation:** `clinical_assertions.csv` gains the found records for such rows (a `not_found`
row at the shifted spelling is withdrawn), `clin_sig_authority_calls.csv` records ClinVar's call for them, and new
conflicts are reported; the cut declares it in `DERIVATION_RECORDS`. The public `compare_clin_sig`, the CIViC legs
and the PubMind leg still ask at the recorded spelling. Enricher only; no model, field or vocabulary moves.

## 2026-12-10 — RM520: ClinVar drafts shared citations for alleles with different reference sequences (a patch, for 0.12)

The ClinVar drafter now includes `ref` when deduplicating studies by coordinate and PMID. The ATM
insertion `C>CT` and deletion `CT>C` at the same position each get a study row for every shared
PMID the draft keeps. To apply this corrected derivation to an affected module, re-run the draft.
It appends the missing rows to `studies.csv`, preserving the existing rows and their order.

## 2026-12-10 — S188: `genes_unmatched`'s description states the rule it is computed by (text only, on `main`)

`PanelProvenance.genes_unmatched` lists the requested genes that no `variants.csv` row names, of any source or
significance: a hand-authored row of a gene, or one drafted under another predicate, takes it off the list. The
field's description, SCHEMAS.md and ENRICHER.md now say so; whether to count only the rows the panel's predicate drew
is RM517, a minor. Nothing computed moves.

## 2026-12-10 — RM504: online, a local FASTA leaves the contigs it does not bind to seqrepo (a patch, on `main`)

Online, `--sequence-uri fasta+file:…` (or `enrich(sequences=SequenceProxy(uri="fasta+file:…"))`) reads a contig the
FASTA does not bind from seqrepo, as a run with no FASTA does, so Ensembl's or UCSC's GRCh38 file no longer costs
the other 15 contigs their REF check, indel VRS ids and CIViC indel rows (S183). **Behaviour change:** such a run now
makes seqrepo requests it did not make in 0.11.0; pass `--offline` (or `offline=True`) to read the file alone, which
now also holds for a proxy built online. The `reference_allele` record's `witness_source` names what answered,
`fasta`, `seqrepo` or `fasta+seqrepo`. Enricher only; no parquet, model or vocabulary moves.

## 2026-12-10 — `v0.11.0`: format, compiler and enricher 0.11.0 (a minor, the `0.11` branch)

**Cut on 2026-12-10 from the `0.11` branch.** An odd minor, fixes and decided work: 0.10's known issues (RM472 to
RM482), RM469's registry of every emitted enricher text, RM459's proxy gene lookups, RM486's answer-store wording,
RM496's honest half (a `fulltext` miss settles only on an article with no supplementary files), RM501's offline
placement of merged and unsupported rsIDs from the new `dbsnp_history` lane, and RM502's ambiguous-rsID rules. Parts
1–3 of RM502, RM500 and RM503, patches built on `main` after the 0.10.0 publish, ride the cut, and so do RM505 and
RM508, patches built for it. The upgrade note is [INTEGRATION_0_11.md](history/INTEGRATION_0_11.md). Publishing to PyPI is the
maintainer's, and the tag `v0.11.0` follows it; `0.11` merges into `main` at this cut.

- **Versions and floors (one number per cut):** all three packages are `0.11.0`, every intra-workspace floor (and the
  enricher's `compat` extra's) is `>=0.11.0`. No third-party floor moved. PyPI's latest at the cut is 0.10.0 for all
  three.
- **Old-reader breaks: raise the format floor first.** One new closed-vocabulary member, the warning code
  `rsid_ambiguous_one_variant`, listed by a test against `v0.10.0`; two new optional fields on `extra="forbid"`
  models (`ResolutionRow.dbsnp_history_release`, `LiteratureRow.supplementary_files`), which a 0.10 format reader
  refuses in a row that fills them. [INTEGRATION_0_11 § 1.0](history/INTEGRATION_0_11.md#10-what-a-010-reader-refuses) has
  them.
- **Behaviour change:** a module citing an rsID dbSNP lists as unsupported now refuses in both modes, since an offline
  enrichment records it `withdrawn` ([INTEGRATION_0_11 § 1.2](history/INTEGRATION_0_11.md#12-behaviour-change-a-module-citing-a-dbsnp-unsupported-rsid-refuses-in-both-modes)).
- **The release record** (`RELEASE_RECORDS["0.11.0"]`, measured from 0.10.0 with polars 2.2.0 on both sides):
  `parquet_schema` and `parquet_bytes` move on 20 of the 22 reference modules (`dbsnp_history_release` in every
  placement struct, `supplementary_files` in `literature.parquet`), every other axis 0/22; `sweep --release 0.11.0`
  green at 8a53d7d6, after RM502 part 4.
- **The derivation record** (`DERIVATION_RECORDS["0.11.0"]`): `needs_rederive("0.10.0", "0.11.0", table)` is `True`
  for `resolution.csv`, `sources.csv` and `literature.csv`, `False` elsewhere
  ([INTEGRATION_0_11 § 1.8](history/INTEGRATION_0_11.md#18-what-a-recompile-moves)).
- **The new lane:** `dbsnp_history` (dbSNP build 157's merged and unsupported archives) is on the hub as
  `just-dna-seq/dbsnp_history`, label `dbsnp_157`; its LFS digests match the verified build.
  [ENRICHING.md](ENRICHING.md#merged-and-unsupported-rsids-offline-the-dbsnp_history-lane) runs it end to end.
- **Reviews:** two review rounds ran on the branch (2026-12-07 and 2026-12-08); neither found a blocker, and their
  fixes are the "review round" entries below.
- **Known issues** ([INTEGRATION_0_11 § 4](history/INTEGRATION_0_11.md#4-known-issues)), each filed for the next minor: RM506,
  RM507, RM509, RM510, and RM511 to RM513, which carry RM502's and RM481's residuals. None returns a wrong answer.
- **Residuals:** `ROADMAP_0_11.md` closed into [history/](history/ROADMAP_0_11.md); the items' records are in
  [ROADMAP_HISTORY § The 0.11 minor](ROADMAP_HISTORY.md#the-011-minor), each with its `**Residuals**`.
  [ROADMAP_0_12.md](history/ROADMAP_0_12.md) holds RM496's supplement search, lists 0.12's items for the pm to size, and keeps
  the methylation minor.
- **Gates at this cut:** CI green at the cut commit (16c0734f: docs, ruff, pytest 3.13 and 3.14; the first run, at
  65c7dd08, failed `ruff format --check` on one conditional from RM502 part 4, fixed in 522abb53, formatting only);
  the network gates (`test_prerelease_gates.py`, 30, `dbsnp_history` included) and the strict docs build green. The
  local suite at RM502 part 4 had 9260 passed; its three Open Targets reds are this host's corrupt cache, not code.
  The dists were built and twine-checked at 16c0734f.

## 2026-12-10 — RM502: strict accepts duplicate rsID labels for one position-authored variant (a minor, for 0.11)

A SURF1 row authored as `9:133352059 A>G` can now pass strict validation and compilation with both
`rs782482707` and `rs2130004034` recorded for one VRS allele. Both modes report
`rsid_ambiguous_one_variant` once across the affected rows and keep the label from the injected
table. An authored rsID, a second VRS allele or a missing allele ID keeps the existing ambiguity refusal.
The acceptance rests on what the artifact carries, so `compile → reverse → compile` under strict keeps the
digest and the finding; after reverse the warning says the other rsIDs are not recorded, since reverse does not
carry `rsid_alternates`.

## 2026-12-08 — RM508: offline enrichment keeps a failed ClinVar-only lookup unreachable (a patch, for 0.11)

When ClinVar is the only installed reference and a locus read fails, `enrich --offline` names the
affected subjects, gives DuckDB’s reason and tells the operator how to repair the snapshot. It writes
no resolution row for an unplaced rsID. A re-derivation keeps its recorded rows byte for byte, and
`strict` refuses any subject still unresolved. If an earlier run recorded a cache `not_found` during
the outage, repair the snapshot and run `enrich --offline --rederive` to replace the row and its source credit.

## 2026-12-08 — RM505: a corrupt Ensembl core leaves coordinate lookups unchecked (a patch, for 0.11)

When a core parquet fails to read, `enrich` now names the affected subjects and continues down the
resolver chain. Offline, rsIDs left without a placement are reported as unreachable in both modes and stay
unresolved, so `strict` refuses them as it does any could-not-ask subject. Re-derivation keeps their recorded rows. The warning gives DuckDB’s reason and, when DuckDB identifies
the file, tells the operator to remove it before running `just-dna-enricher cache pull --only ensembl`.
Callers of the two local `lookup_loci` readers can catch `EnsemblReferenceUnavailable` and
`ClinVarReferenceUnavailable` under their respective reference errors.

## 2026-12-08 — 0.11 review round 2: merge provenance survives reverse and withdrawals refuse across subject tables (a minor, for 0.11)

RM501 now records which dbSNP history release supplied a merge and which Ensembl release
placed its target. Compile, reverse and recompile credit both sources and give the same
instructions for an ambiguous merge. Validate and compile refuse a withdrawn rsID in every
resolution subject table, including a study's LD proxy. Offline history reports distinguish
an rsID absent from both archives from a failed lookup. Strict asks for the history snapshot
only for cache misses with no recorded history read. Both reports count their subjects and
show bounded examples. The history builder checks both archive checksums before downloading
either archive and verifies the bytes it receives.
A history snapshot missing one of its members is no longer reported unreadable: `cache status`
says the place is occupied and `cache prepare` pulls it again, while an offline enrichment treats
its misses as could-not-ask, so a re-derivation keeps the recorded placements.

## 2026-12-08 — RM501: offline enrichment places merged and unsupported rsIDs from dbSNP history (0.11, uncut)

An Ensembl snapshot miss can now resolve through dbSNP build 157. A merge keeps the authored rsID
and records the target whose coordinates it uses. An unsupported record can supply a last GRCh38
placement, marked withdrawn so both compile modes refuse it. Re-derivation names a lost placement,
and the strict compiler explains what a snapshot miss can mean. `dbsnp-history build` cuts the lane from
local archives, and `dbsnp-history publish` uploads a built snapshot without downloading again.

## 2026-12-07 — 0.11 review round 1, C4, C6 and S4: mixed-fill wording is pinned, HLA tables declare their name fields, and new enricher texts require pins (a minor, for 0.11)

The compiler warning catalogue now gives the complete sentence for different genotype fills at
one mirrored site (RM481). The HLA assignment check reads an explicit name-column declaration
from every optional table kind, and a format test checks those columns against the model’s
validators (RM475). Each new enricher diagnostic occurrence must name a test that asserts its
fragment. Only the unpinned occurrences recorded at this review are exempt (RM469).

## 2026-12-07 — 0.11 review round 1, (a) and (b): pinned citations share an existing supplement lookup and unverified negatives stay blank (a minor, for 0.11)

A complete literature pin now costs no request for supplementary files. A pin can pick up a
positive flag alongside a new PMID. If the shared search fails, only the required PMIDs are asked
again. Europe PMC’s negative flags leave the column blank and preserve an earlier true on
re-derivation. Only an authored false settles a body miss. Injected 0.10 clients and public
fulltext overrides keep supplying their text for both PMC articles and preprints.

## 2026-12-07 — 0.11 review round 1, (c): cache lanes report failed filesystem inspections (a minor, for 0.11)

On a shared cache base, `cache status` reports an unreadable lane with its path and the operating
system's error, and continues with the other lanes. Pull and prepare report the failed inspection
before provisioning over a copy they could not check. An enrich run with HLA names completes when
it cannot list the IPD-IMGT/HLA directory. Its verification record says why the check was skipped.
`draft-panel`, `civic reproduce` and `hint variant` report an unreadable ClinVar, CIViC or PubMind table the same
way and finish, where they raised; a panel drafted without its citations table says why it has no studies rows.

## 2026-12-07 — RM475: HLA assignment checks cover haplotype definitions and both diplotype members (a minor, for 0.11)

`enrich` checks names in all three PGx name-bearing tables against the pinned IPD-IMGT/HLA
release. The verification record lists the tables read. A deleted or unassigned name counts once,
and its warning identifies every authored row that uses it.

## 2026-12-07 — RM480: the FASTA identity cache detects an edited base under a restored mtime (a minor, for 0.11)

A fresh reader re-hashes the requested contig when the FASTA's change time or inode changes,
even if its size and modification time match the cached values. The same check covers the index.
Readers refresh older two-field caches on first use.

## 2026-12-07 — RM473: cache commands identify a damaged IPD-IMGT/HLA snapshot (a minor, for 0.11)

The enricher checks both allele lists and their licence against the digests in `release.json` each
time it resolves the local snapshot. A truncated list used to show as present until an HLA check
tried to read it. Now `cache status`, `cache pull` and `cache prepare` identify the snapshot and the
file that failed verification. `enrich` withholds the HLA assignment and records the same reason.

## 2026-12-07 — RM496: a fulltext miss settles only when the article has no supplementary files (a minor, for 0.11)

The literature pass records the source’s answer in the optional `supplementary_files` column and
names articles whose supplementary files it did not search when a body quote is missing. Hits still
count. A row written by 0.10 or earlier has an unknown flag, so a 0.11 reader settles only its hits.
Earlier manifests can overstate `literature.quotes_checked`. Upgrade the reader before writing the
new column. Re-run literature enrichment to fill the flag where the source answers, then recompile
to publish the corrected denominator.

## 2026-12-07 — RM479: an unreadable local FASTA withholds the affected read (a minor, for 0.11)

Removing an open FASTA during enrichment now leaves the affected REF checks unread and indels
that need the reference unminted. The reason names the file and the filesystem error class. Ensembl
withholds a locus that needs the missing anchor, and CIViC and CPIC drafting withhold results that
need those bases. A later run can read the restored reference through the same proxy.

## 2026-12-07 — RM486: a bypassed answer store reports live counts per source (a minor, for 0.11)

With `--no-answer-store` or an empty `JUST_DNA_ANSWER_STORE`, the enrichment report prints
`Live lookups (answer store off)` with each source and its live subject count. Seqrepo reads
across accessions share one line. With the store enabled, readers can still grep `Answer store `
for the per-release counts, including a cold store's misses.

## 2026-12-07 — RM482: the public-name walk checks constants and type aliases (a minor, for 0.11)

C6 now checks public module-level assignments and type aliases in all three packages against
`v0.9.0`. A name can be documented in its tier reference, in a `#:` comment immediately above
the definition, or in a string literal immediately below it. Classes and functions still need
both their own docstring and a tier-reference mention.

## 2026-12-07 — RM477: atomic sidecar writes preserve file permissions (a minor, for 0.11)

`layout.atomic_writer` gives a new file mode `0o666 & ~umask` and keeps the mode of a file it
replaces. The FASTA index and its refget digest cache now use the same writer. Sidecars written
by the shared writer in 0.10 are `0600` and keep that mode when rewritten. To share one, use
`chmod` once to grant its readers access. Subsequent rewrites preserve that choice.

## 2026-12-07 — RM472: the answer store replays anchored Ensembl indels without a sequence read (a minor, for 0.11)

A host that shares an Ensembl answer store can now replay an insertion or deletion with the same
position and alleles the live resolver returned, even without a sequence service. The store keeps
the padded alleles beside the raw REST mapping and checks the assembly and contig accession on
replay. A raw-only 0.10 entry gains its anchor on the first successful sequence read. If that read
is unavailable, the diagnostic names the rsID, the source and the reason it still needs a read.

## 2026-12-07 — RM476: independent release probes and FASTA hashes can run together (a minor, for 0.11)

Concurrent lookups in one run share the release probe for each source. A slow probe leaves other
sources free to answer. The live answer store retries a busy SQLite transaction once and can serve
a cached answer while another connection waits to write. Local FASTA readers hash different contigs
in parallel and share the digest for each contig. Building a sequence proxy or checking its local
reference leaves its interval memo available to other threads.

## 2026-12-07 — RM459: folded and joined gene lookups can use the registry’s proxy (a minor, for 0.11)

The enricher accepts a proxy gene lookup when every reply describes the same comparison the
local reader uses, including membership in a semicolon-joined cell. If a reply omits that
description or gives another, the holder asks Hugging Face for the whole lookup. With Hugging
Face off it reports could-not-ask and gives the reason. Whole-cell exact lookups still work
with registries older than 0.35.

## 2026-12-07 — RM474: the genotype-mismatch check reads every stated conclusion register (a minor, for 0.11)

An author who copies another genotype's wording into `conclusion_lay` or `conclusion_concise` now
gets the same warning as for `conclusion`. Validate and compile append the field name to the existing
`conclusion_names_other_genotype` text. The same slip in two fields gives two warnings, and a hint
points to each affected cell.

## 2026-12-07 — RM481: each mirrored site gets one fill warning (a minor, for 0.11)

When an authored coordinate row claims the deletion at `11:108256251:CT:C`, the compiler reports
that it skipped the rsID row's fill on that deletion. Earlier it could also say that it filled both
spellings. The compiler now counts each mirrored position once under
`rsid_genotype_reads_as_two_events` for that rsID, even when several authored genotypes occur there.

## 2026-12-07 — RM478: CI fails when release tags are unavailable (a minor, for 0.11)

Both Python jobs set `JUST_DNA_REQUIRE_TAGS=1`. A shallow checkout or one without release tags
now fails the tests that read tagged source, including the package and dependency-floor checks.
Local runs can still skip comparisons when their checkout lacks the history.

## 2026-12-07 — RM469: the warning-text walk covers every enricher module (a minor, the `0.11` branch)

A warning added to an older enricher module now fails the suite until its stable fragment is in
`enricher/tests/emitted_texts.py`. Removing a registered emission also fails, even when another call
still says the same words. Entries name the test that pins the wording where one exists. The change
lives in the tests; built 2026-11-27 and held on its branch until 0.11 opened.
The walk now also counts warnings appended through an attribute and warnings added with `extend`.

## 2026-12-07 — RM502: re-derivation keeps a recorded candidate rsID and strict names the overlay (a patch on `main`, uncut)

At the SURF1 allele `9:133352059 A>G`, the snapshot gives both `rs782482707` and `rs2130004034`.
A first back-fill now picks the lower number, `rs782482707`. Re-deriving keeps either recorded rsID
while it still qualifies, so an unchanged label no longer reads `renamed`. If the recorded rsID has
disappeared, the lowest remaining number wins. Several candidates still give `status=ambiguous`.
Strict's refusal now tells the author how to update `rsid` and `status` in `overrides.csv`. That
choice survives re-derivation and gives the same `artifact.digest` on both strict compiles.

## 2026-12-07 — RM503: no enricher test reads the developer's cache base unless it says why (a test-only patch on `main`, uncut)

- **The enricher suite's cache fence, `no_ambient_caches`, is autouse.** Every test runs with the cache base and every
  lane's variable pointing at an empty directory. A test that means to read the developer's snapshots carries
  `@pytest.mark.ambient_caches(reason=...)`, and the bare marker fails the test. Nothing outside the tests changes.
  Before, a test that named no lane read whatever the base held, and on 2026-12-07 one asked data.clinvar-gkm.org
  about the snapshot it found.
- **A ClinVar draft test counted every warning naming `--max-citations`** (20b360f4), and RM494 added a second one; it
  runs only where a local ClinVar snapshot exists.

## 2026-12-07 — RM500: a CPIC draft names what the local FASTA could not serve (an enricher patch on `main`, uncut)

- **`draft --gene` (and `pgx_draft.draft_gene`) with `--sequence-uri fasta+file://…`:** when a notation could not be
  spelled because the local FASTA could not serve the read, the `reference_unreadable` line now appends the FASTA's own
  reason, "The local FASTA could not serve the read: local FASTA: 2 digest mismatch (found …, expected …)", as the
  CIViC drafter already did. Before, a FASTA whose contig fails its refget digest (Ensembl's chromosome 2, for
  UGT1A1) got the same three causes as a run with no FASTA, none of them true (S179). The fixed sentence is unchanged,
  so a grep for it still matches; a run with no FASTA prints exactly what it did.

## 2026-12-04 — `v0.10.0`: format, compiler and enricher 0.10.0 (a minor, the `0.10` branch, cut again)

**Cut on 2026-12-04 from the `0.10` branch, the second cut of 0.10.0.** The first, on 2026-11-28, was never tagged or
published; the maintainer placed two changes inside 0.10.0 before its publish (desk #470: STRchive's grade goes into
`gene_validity.csv` and `repeat_grades.csv` never ships, RM498; desk #469: the all-spellings mirrored case moves to
`rsid_genotype_reads_as_two_events`), and the re-cut also takes the patches built on `main` since (RM490 to RM494),
RM487, RM488 and RM499. An even minor: a release says which derived tables an enricher upgrade asks you to re-derive
(RM399, RM441); three optional authored additions (RM435's study effect direction, RM265's panel provenance, RM302's
conclusion registers); STRchive's grades as `gene_validity.csv` rows (RM498); offline left-alignment against an
operator's own GRCh38 FASTA (RM385, with S167 for indexing); a host-wide store of live answers keyed by the release
that answered (RM468); HLA names checked against a pinned IPD-IMGT/HLA release (RM350); and RM460's warning code.
**RM471**, the enricher patch built on `main` for a 0.9.1 that was never cut, ships inside 0.10.0 on the pm's word. The
upgrade note is [INTEGRATION_0_10.md](history/INTEGRATION_0_10.md). Publishing to PyPI is the maintainer's, and the tag
`v0.10.0` follows it; `0.10` merges into `main` after the publish.

- **Versions and floors (one number per cut):** all three packages are `0.10.0`, every intra-workspace floor (and the
  enricher's `compat` extra's) is `>=0.10.0`. No third-party floor moved. PyPI's latest at the cut is 0.9.0 for all
  three.
- **Old-reader breaks: raise the format floor first.** Eight new closed-vocabulary members (six warning codes, the
  `provisional` classification and the `hla_allele_assignment` verification check), listed by a test against
  `v0.9.0`; new fields on `extra="forbid"` authored models, which a 0.9 compiler refuses in a reversed 0.10
  module. A 0.9 reader ignores the new manifest key.
  [INTEGRATION_0_10 § 1.0](history/INTEGRATION_0_10.md#10-what-a-09-reader-refuses) has the table.
- **The release record** (`RELEASE_RECORDS["0.10.0"]`, measured from 0.9.0, re-measured at this cut with both sides on
  polars 2.2.0, the lock's): 22 of 22 reference modules move `manifest_fields` only (the new key `panel_provenance`,
  null where unstated); every other axis 0/22, `sweep --release 0.10.0` green. RM491, RM492 and desk #469 fire on
  none of the reference modules.
- **The derivation record** (`DERIVATION_RECORDS["0.10.0"]`, S164): `needs_rederive("0.9.0", "0.10.0", table)` is
  `True` for `sources.csv` (RM350) and `literature.csv` (RM471), `False` elsewhere; STRchive's `gene_validity.csv` rows
  (RM498) come from the new `strchive-validity` command, run plainly. The record explains why RM385 and RM460 reach no
  derived table.
- **Reviews:** the consumers' preview ran on the first batch (`992e85b1`); two review rounds ran (the last on
  `12975c1d`), neither found a blocker. RM498, built after them, had its own independent read before it merged; its
  four findings were fixed (235dc5f8).
- **Known issues** ([INTEGRATION_0_10 § 4](history/INTEGRATION_0_10.md#4-known-issues)), each filed for 0.11: RM472 to RM477
  and RM479 to RM481 from the two rounds, RM478 and RM482. None returns a wrong answer. RM459 is carried from 0.9.
  RM490, a known issue of the first cut, is fixed inside this one.
- **Residuals:** `ROADMAP_0_10.md` closed into [history/](history/ROADMAP_0_10.md); the items' records are in
  [ROADMAP_HISTORY § The 0.10 minor](ROADMAP_HISTORY.md#the-010-minor), each with its `**Residuals**`.
  [ROADMAP_0_11.md](history/ROADMAP_0_11.md) holds 0.11's fifteen items and the methylation minor. INTEGRATION_0_9 moved to
  [history/](history/INTEGRATION_0_9.md).
- **Gates at this cut:** the suite (8710 passed, 152 skipped, none red, with RM499 in), strict docs, the network gates
  (`test_prerelease_gates.py`, 28) and the `-m network` tests green; the live run's two reds were ClinVar-GKM's line
  move (RM499, fixed) and one Open Targets listing timeout that passed on re-run.

## 2026-12-04 — RM499: the ClinVar-GKM lane reads line v1/1.3 (a patch, ships in the 0.10.0 re-cut)

ClinVar-GKM froze `v1/1.2` on 2026-12-03 and publishes `v1/1.3` (release 2026-11-29), so the lane's pin moves. The two
tables it reads, `allele` and `variation`, have the same columns and types in both lines' Parquet, the licence is the
same, and a full build from 1.3 ran clean (310,998 indel rows). Without it a 0.10.0 host would refuse the lane with RM470's "frozen, superseded by v1/1.3" and nothing to
upgrade to. Found by the re-cut's live network run.

## 2026-12-04 — RM488: the wheel-contents tests build the enricher once per run, whatever the worker count (a patch, ships in the 0.10.0 re-cut)

`uv build` writes into the enricher's source tree, so two xdist workers building at once could read each other's
half-written tree (one failure in the first 0.10.0 cut's `-n 2` network run, passing alone). The fixture now takes a
`flock` on one directory per run, the first worker builds there and the rest read that build. Tests only; the dists
are unchanged. Three runs green: twice under `-n 3`, once serially.

## 2026-12-04 — RM487: `ipd-imgt-hla` says what it is in `just-dna-enricher --help` (a patch, ships in the 0.10.0 re-cut)

RM350's command group was registered with no help text, so the root `--help` listed it blank. It now reads "Build the
IPD-IMGT/HLA allele-name snapshot the HLA name check reads, on each host, at a pinned release.", and a test walks every
group the root app registers, so the next one cannot ship without a line (seen failing first on `ipd-imgt-hla`).

## 2026-12-04 — RM498: STRchive locus grades travel in gene_validity.csv (a minor, for 0.10)

`strchive-validity` writes one assertion per catalogue locus for the module’s genes, beside ClinGen
and GenCC assertions. The locus ID distinguishes the three HOXA13 records for the same disease.
STRchive’s `Provisional` maps to `provisional`, meaning the locus awaits curation, not a weak grade. A new word, or
several on one locus, stays in `classification_raw` with the grade empty, and the pass warns. Each producer
refreshes only its own assertions and terms (`--rederive` is new on `gene-validity` too), and an export with no
assertions is could-not-ask. This replaces RM294’s separate table before publication (the maintainer, desk #470:
"No table = no NEW table"): `repeat_grades.csv`, its manifest field and signature, the `repeat_grade` source layer
and the STRchive pass inside `enrich` are gone, and grades now come only from `strchive-validity`.

## 2026-12-04 — desk #469: a mirrored site whose every spelling is claimed counts under its own code (a minor, for 0.10)

When the module's own coordinate rows claim every spelling of a mirrored insertion and deletion, the rsID row is
left with no position, and the sentence naming the claimed keys now carries `rsid_genotype_reads_as_two_events`
instead of `rsid_no_hosting_locus`. A warning code names its fix, and the fix is the one every mirrored site takes:
replace or drop the rsID-only row (the maintainer, reversing the question's default before 0.10.0 is published).
`resolution.ALL_SPELLINGS_CLAIMED_CODE`, which held the old choice, is gone; it was never published.
`rsid_no_hosting_locus` keeps the row whose candidate loci all contradict its genotype.

## 2026-12-01 — RM494: `clinvar_draft` spends `--max-citations` on the narrowest papers and names the frameworks it kept (patch, enricher only)

- **Ordering**: a variation's PMIDs are now kept in ascending breadth (how many variations ClinVar links each PMID
  to, read off the same citations table), the PMID breaking ties, where they were kept in PMID-string order.
  ACMG/AMP 2015 (`25741868`, 900,244 variations) used to take one of the three slots on 102,358 of the 170,699
  variations with more than three citations (S173).
- **A drafting warning**, aggregated by PMID: `N drafted studies.csv row(s) cite a PMID ClinVar links to 10,000 or
  more variations, more likely the classification method a submitter used than a study of the variant: 25741868
  (900,244 variations, K row(s)), …; review them before keeping.` The rows are kept: `studies.csv` is mandatory
  grounding, and a count is evidence about a paper, not a verdict on a row.
- **Tests**: three in `test_clinvar_draft.py`, on a citations fixture with one broad and one narrow PMID.

## 2026-12-01 — RM493: `placement_verdict`'s documentation says the verdict is over every ALT the row lists (patch, words only)

- **`ResolutionRow.placement_verdict`'s description, `vocab.VALID_PLACEMENT_VERDICTS`' comment and SCHEMAS.md** said
  `unplaced` means the witness holds no placement of "this allele". The enricher judges a row over every ALT it lists
  (`placement.compare_placements`), so a multi-allelic row whose witness holds only the allele a module is about reads
  `unplaced`: HFE's `rs1800562` at 6:26092913 G>A,T, which ClinVar holds as G>A (S172). The words now say so. **No value
  moves**; a per-ALT verdict is a recorded residual, not placed.

## 2026-12-01 — RM492: a pseudoautosomal variant authored on Y is named as the X locus's twin, not as a merge or a build (patch, compiler and enricher)

- **`rsid_coordinate_disagrees`** (compiler, both modes): when the authored coordinate is on Y, is the PAR partner of a
  locus the resolution table holds, and has the same `ref`, the reading after the pinned `(reference disagreement`
  phrase is ` — Y:{y} is the pseudoautosomal twin of X:{x}, one place spelled on two contigs, and the X spelling is the
  one a GRCh38 analysis set calls and enrich records: author X:{x})`. S171: SHOX's `rs137852556` authored as
  `Y,640851,C,T` was refused as a bare "reference disagreement" with nothing naming the fix. **The strict refusal stays**
  (a Y row selects no record in a GRCh38 analysis set), and so do the code and `authored_event=different_event`.
- **The same clause** follows `positional_identity_contradicted`'s `chrom` sentence for the PGx tables, and replaces the
  enricher's `may be a dbSNP merge, or a coordinate from another build` hedge where a link places the rsID on X alone.
- **`lookup_variant`** adds an `info` finding when an rsID's loci are such a pair: `Y:{y} and X:{x} are one
  pseudoautosomal place spelled on two contigs, not two variants to choose between: author X:{x} …`. `ambiguous` and
  `loci` do not move.
- **Lint** (`inspect_rows`): two same-key rows that differ only as twins get `; the two rows differ only as Y:{y} and
  X:{x}, … keep the X:{x} row` after `duplicate of row N — same key …`. Still an error.
- **Words in the schema**: the `different_event` member's comment in `vocab.py` and `ResolutionRow.authored_event`'s
  description say a twin reads `different_event`. No member added.
- **Tests**: `compiler/tests/test_par_twin_wording.py` and three in `enricher/tests/test_par_selection.py`, on PAR1 and
  PAR2 (`rs184115031`, where the offset is not zero); a partner position with another `ref` keeps today's sentence.

## 2026-11-30 — RM491: a heteroplasmy row naming no variant is no longer told it joins by rsID or to run enrich (patch, compiler only)

- **`positional_rows_unjoinable`** (validate and compile, both modes): rows with no `rsid` and no `chrom`+`start`
  get their own clause. Only `heteroplasmy.csv` can hold one (its identity is optional since 0.5.1, so a 0.4
  gene-keyed table keeps compiling), and the old sentence said such a row "joins by rsID only" and advised
  `just-dna-enricher enrich`, neither true (S170). Now: `… have no chrom+start and no rsid either, so they name no
  variant: no VCF record selects them by either key and no pass can place them; give each row the variant it is
  about (rsid, or chrom+start).` A table holding both shapes keeps the rsID sentence and its remedy for the rows with
  an rsID (`joins by rsID only for N of them`) and adds `The other M name no variant at all …`. The phrase `have no
  chrom+start` and the warning code are unchanged; nothing is refused. COMPILER.md's warning catalogue carries both
  shapes.
- **Tests**: three in `test_positional_joinability.py` on `mt_heteroplasmy` cut to m.3243A>G's blood bins; two were
  red on the old code.

## 2026-11-30 — RM490: a coordinate-keyed `lookup_variant` returns ClinVar's call at the authored allele (patch, enricher only)

- **`lookup.lookup_variant`** (and `hint variant`): the clinical leg asks ClinVar at the authored `(chrom, start, ref,
  alts)` as well as at the alleles an rsID resolved to, as the PubMind leg already did. A position key fills
  `rsid_candidates` and never `loci` (RM125), so until now a coordinate-only question asked ClinVar at nothing:
  `chrom="6", start=26092913, ref="G", alts="A"` (HFE C282Y) returned an empty `clin_sig` beside `clinvar` in
  `checked`, and the same for m.3243A>G (S169). Each allele is asked once whatever the contig spelling, so both keys
  together list no record twice.
- **Two new `info` findings on `clin_sig`**, so an empty list is never silent: `clin_sig unchecked: no allele to ask
  ClinVar at (give ref and alts, or ask by rsid: …)` when there is no allele to ask, naming the position's rsID
  candidates; and `clin_sig: ClinVar holds no record at 6:26092913 G>C`, which adds that the allele was read at the
  author's spelling and not checked against Ensembl when it came from the coordinate alone.
- **`checked` is unchanged**: it names the coordinate links that answered. A per-question `checked` was declined for now
  (the pm, 2026-11-30); it reopens if the reporter still asks after this ships.
- **Tests**: five in `test_remote_snapshots.py` on the real ClinVar slice (HbS, rs334), local and through the proxy; four
  were red on the old code.

## 2026-11-28 — 0.10 review round 2: re-derive records account for missing releases and each table’s history (a minor, cut as `v0.10.0`)

The registry can now ask whether a licence table needs re-deriving across 0.7.3 to 0.8.0 and get
`True`. RM383 retires a source that the committed resolution rows or rewritten concordance calls
no longer name. The 0.8.0 record also covers corrections to fact tables and the two concordance
files, and 0.8.9 records the licence row that RM448’s restored placement can earn. Both release
queries walk the published enricher versions (single 3, RM399 and RM441). A missing record
withholds an all-clear. The newest-release query returns `None` for `repeat_grades.csv` across
the history through 0.9.0. Its first writer ships in 0.10.0.

## 2026-11-28 — 0.10 review round 2: mirrored rsID fill warnings are actionable (a minor, cut as `v0.10.0`)

A catalog can now subtract `compilation.carried` from `compilation.warnings` and still show the
author every `rsid_genotype_reads_as_two_events` finding (RM460, single 1). Replacing the rsID row
with the intended event’s coordinate clears each one, including a fill narrowed by a witness.
The tests also pin the words that tell an empty placement verdict from a second source that was
asked and could not decide (single 6).

## 2026-11-28 — 0.10 review round 2: a short FASTA window withholds the placement (a minor, cut as `v0.10.0`)

A local FASTA read past the end of a contig now reports the chromosome and its length (R3, RM385).
Previously, GRCh38’s final MT bases could move `MT:16599 A>AA` to the nonexistent position 16598.
Alignment now requires bases through the end of REF, so CIViC also withholds a deletion anchored
on the last base if the deleted sequence would extend beyond it. Reads ending exactly at the last
base still work. The shared sequence memo stores only answers that cover the interval requested.

## 2026-11-28 — 0.10 review round 1: new public Python names are documented in each tier (a minor, cut as `v0.10.0`)

The tier references now name the public definitions added since `v0.9.0` (C6). A caller can
look up what an unanswered HLA check returns, which repeat keys contribute to the grade report,
and what a missing release means for a stored answer. A test reads the tag and compares it with
the working tree across all three packages, checking both the source docstrings and the tier references.

## 2026-11-28 — 0.10 review round 1: draft-panel keeps authored panel provenance (a minor, cut as `v0.10.0`)

ClinVar `draft-panel` now includes genes from both `panel_provenance:` and the deprecated `panel:`
in the block it prints (C2, RM265). It keeps an authored reference pin when the snapshot omits its
digest, and names both pins before writing any rows if they disagree. A blank gene cell in
`variants.csv` decides nothing, so the listed genes stay listed and the run warns that
`genes_unmatched` may overstate, on both real and dry runs.

## 2026-11-28 — 0.10 review round 1: old-reader breaks are listed, FASTA indexes respect umask and unstated study directions preserve the digest (a minor, cut as `v0.10.0`)

The [upgrade note](history/INTEGRATION_0_10.md) lists the closed vocabulary members a 0.9 reader refuses,
including the `repeat_grade` source layer (C1). A test compares the list with the tagged v0.9.0
models and vocabularies. A 0.9 compiler also warns about the filename `repeat_grades.csv`.

The FASTA index writer now applies the operator’s umask when it creates or replaces a `.fai`,
so another account can read a shared index when permissions allow (C7). The compiler omits
`effect_direction` from `studies.parquet` when every study leaves it blank, preserving the
previous study columns and avoiding a digest change from that column alone (single 2).

## 2026-11-28 — 0.10 review round 1: repeat regrades replace old answers and HLA checks name their input (a minor, cut as `v0.10.0`)

**C3 (RM294).** When STRchive revises a locus, the next enrich run replaces its grades, disease label and
release. A full re-answer refreshes the licence row. A repeat with several catalogue records keeps them
all and counts once as contested. Padding around an evidence word no longer creates duplicate rows.
An unavailable catalogue leaves recorded grades in place, including under `--rederive`.

**C5.** Repeat grades and bands, HLA assignments, the PGx gene roster and ACMG secondary findings
compare gene symbols through `gene_key`. Authored spellings survive the join.

**C4 (RM350).** The HLA assignment record names the table that supplied its names, currently
`allele_function.csv`. An unreadable allele-function or repeat-allele table skips its own pass and
gives the load error in either mode. The IPD reader refuses a final section title with no CSV header.

## 2026-11-28 — RM302: a conclusion can carry lay and table-cell wordings (a minor, cut as `v0.10.0`)

Authors can add `conclusion_lay` and `conclusion_concise` to variants, diplotypes, drug-response
variants and measure bins. The existing `conclusion` is the detailed wording. Either optional text
changes the authored content signature and survives reverse. Leaving both blank preserves both
the content signature and the artifact digest. The annotation key is unchanged, and `language` is
reserved for the separate question of which language the author used.

`reverse` now orders the two alleles of an unphased genotype without regard to case, as the compiler
does. A mixed-case genotype such as `a/G` used to be written back as `G/a`, missed its annotation, and
came back with an empty conclusion. It now round-trips.

## 2026-11-28 — S167: the enricher writes a FASTA's .fai itself (a minor, cut as `v0.10.0`)

A host with only the enricher installed can now run `just-dna-enricher fasta index PATH` after
unpacking its GRCh38 FASTA. The command writes the five-column index beside the reference and
prints its path and contig count. The same writer is available as `fasta.write_fasta_index(path)`.
It checks the file in one pass and replaces the index only after every contig passes. The MT
fixture produces the same bytes as `samtools faidx`, and so does NCBI's full `GCF_000001405.40`
FASTA (705 contigs, 3.3 GB), measured by the lead on 2026-11-28.

## 2026-11-28 — RM265: drafted panels retain their requested genes and reference pin (a minor, cut as `v0.10.0`)

Move `genes`, `significance` and `reference_sha256` from `panel:` into the optional
`panel_provenance:` block. It also records `genes_unmatched`, so a reader can distinguish a
gene that yielded no row from one the author never requested. Both identity hashes stay the
same and reverse restores the authored block. Validate and compile flag unmatched genes outside
the request or present in variant rows. The deprecation now explains when to fill the licence
row’s `dataset` and when the old block can go.

ClinVar `draft-panel` prints the merged block for the author to paste, including on a dry run.
A different snapshot digest stops the draft before it writes rows.

## 2026-11-28 — RM294: STRchive’s association grades travel with repeat loci (a minor, cut as `v0.10.0`)

`just-dna-enricher enrich` now fills `repeat_grades.csv` for the repeats a module carries.
Both ARX disease records survive a join on either published motif spelling. Each row keeps
STRchive’s wording, including `Refuted` and `Provisional`, and names the catalogue record
and its release when known. The compiler carries these facts into `repeat_grades.parquet`
and warns if a grade’s repeat key has disappeared from the module.

## 2026-11-28 — RM350: HLA allele names are checked against a pinned IPD-IMGT/HLA release (a minor, cut as `v0.10.0`)

`enrich` checks authored HLA names at their stated resolution. A deleted name carries the
curators' explanation. An unassigned name carries the release searched. Both are warnings in
strict mode. An unavailable list produces a skipped verification record. The per-host
`ipd_imgt_hla` cache keeps the curators' release files verbatim and the check credits their
citations in `sources.csv`. It has no publisher. A reader of the new verification check needs
`just-dna-format` 0.10.

## 2026-11-27 — RM460: mirrored-site fills have their own warning code (a minor, cut as `v0.10.0`)

The compiler now counts a genotype that reads as an insertion and a deletion at the same site under
`rsid_genotype_reads_as_two_events` in `compilation.warnings_summary`. Narrowing the fill to one spelling
clears the old expansion count. Filling both spellings still produces a separate
`rsid_expanded_to_multiple_loci` finding for the rows actually emitted. Where authored coordinates claim
every spelling, the sentence about the skipped fill keeps `rsid_no_hosting_locus`. The warning text,
the filled rows and the treatment under `--strict` are the same as in 0.9.

**Old-reader break.** A format reader older than 0.10 refuses a manifest whose `warnings_summary` contains
the new key. This was measured on `hboc_palb2` during the 0.8.9 build. Consumers should raise their
`just-dna-format` floor to 0.10 before reading such manifests.

## 2026-11-27 — RM399, RM441: an enricher upgrade says which tables to re-derive (a minor, cut as `v0.10.0`)

RM399 and RM441 give readers one offline route for a reference lane move and a corrected
derivation. `just_dna_enricher.derivation_records.needs_rederive` reports both the 0.8.0
Ensembl switch and 0.8.5's rsID correction for `resolution.csv`. A reader can ask for the
releases, causes and items behind the answer. S161's kept table can be used across 0.8.9 to
0.8.10, and an unexamined release still answers *cannot say*. S156's newest enricher release
that could change a table is computed from the same records. The format's release records
continue to answer the compiled-output question.

## 2026-11-27 — RM435: a study can state its effect direction without a size (a minor, cut as `v0.10.0`)

`studies.csv` accepts the optional `effect_direction` column. A replication study can now say
that its effect allele increases or decreases the measured trait even when the paper prints
only a direction and a P value. The column survives compile and reverse. Stating it changes
`content_signature`, and an empty or absent column keeps the existing signature.

A direction without an allele keeps the study row and warns with `paired_field_half_stated`.
Validate and compile also warn when a stated direction disagrees with the size on its measure's
scale, including in strict mode. The new warning code `study_effect_direction_disagrees_with_size`
is an **old-reader break**. A format reader older than 0.10 refuses a manifest whose
`warnings_summary` contains that key.

## 2026-11-27 — RM385: an offline run can use a verified local GRCh38 FASTA (a minor, cut as `v0.10.0`)

An operator can now give `enrich` or `vrs mint` a local reference with `--sequence-uri`, or pass a
`SequenceProxy` with a `fasta+file:///…` URI to `enrich()`. The enricher checks each requested
contig against its GRCh38 refget digest before using it to left-align an indel, mint its VRS ID or
check an authored REF. A missing or mismatched contig stays unread and the report names the reason.
The REF attestation names the answering source, `fasta` or `seqrepo`. Both source fields already
accept free text. The new reader uses the adjacent FASTA index and caches digests beside the
reference. It adds no dependency or cache lane.

For preview finding S165, `SequenceProxy.contig_identity()` reports which GRCh38 primaries the
local FASTA can serve. Pass the chromosomes used by a module to hash only those contigs. Each
record gives the indexed name, expected accession, computed digest and binding status. The reader
also recognizes NCBI's versioned RefSeq names, using the enricher's existing chromosome map.

For preview finding S166, a host can share one GRCh38 proxy across runs by passing it to
`EnsemblResolver(sequences=proxy)`, `enrich(..., sequences=proxy)` and
`draft_panel_from_civic(..., sequences=proxy)`. This covers the anchor bases used for one-sided
indels and the windows CIViC reads for left-alignment. The CLI accepts `--sequence-uri` on
`draft-panel --source civic`, CPIC `draft` and the `civic reproduce` reference cross-check.
The host supplies the indexed FASTA.

## 2026-11-27 — RM468: repeat online lookups reuse answers from the same release (a minor, cut as `v0.10.0`)

Two modules that ask about the same rsID can now share its answer. Ensembl states its REST release
and NCBI states its build per database before the client reads the host's SQLite store. A moved
release sends just that source's subjects back to the service. Remote seqrepo intervals use their
refget accession as the release. An explicit absence survives a re-run. A failed request or a source
without a release gets another live lookup. `JUST_DNA_ANSWER_STORE` chooses the file or disables it
when empty, and `--no-answer-store` bypasses it for one command. The enrichment report gives the
release and the number of subjects served from the store and asked live.

Preview finding S163. Reusing a live client or a `LookupClients` bundle now checks the serving
release on each call. A host can pass its store as `LookupClients(answer_store=...)`, or wrap several
lookups in `answer_run(...)` to share one probe per source and one set of usage counts for the batch.

## 2026-11-27 — RM471: a `provenance_regex` timeout counts the match, not the matching process's start-up (patch, enricher only, no 0.9.1: shipped in `v0.10.0`)

- **`literature.regex_matches`**: the child process sends a ready signal before it matches, and the timeout
  (`regex_timeout`, 5 s by default) starts there. Under `forkserver` the child's start-up imports the enricher, 2 to
  4 s on a loaded machine, and was charged to the match, so a trivial pattern could be recorded as not checked. The
  start-up has its own 60 s allowance and its own warning, "the matching process did not start within …"; the
  "exceeded" warning is unchanged and now says the pattern ran. No answer changes on an idle machine.
- **Tests**: the AVI interrupt test checks that no in-flight stand-in `tabix` ran to its end rather than timing the stop
  (it failed at 5.17 s under load); three new tests pin the regex start-up apart from the match.

## 2026-11-26 — `v0.9.0`: format, compiler and enricher 0.9.0 (a minor, the `0.9` branch)

**Cut on 2026-11-26 from the `0.9` branch**, built from 2026-11-16 to 2026-11-26: the enricher reads its reference data
wherever it lives (local disk, then the registry's proxy, then Hugging Face), and the format tier gains
`snapshot.parse_release` and `snapshot.is_whole_build`. Six items: RM430, RM431, RM443, RM437, RM404 and RM412's
second half with its `--rehearse-download` flag; RM412's half 1 (the per-lane release probe) stays open, parked. A
first cut on 2026-11-19 was never published: **the rescope** (the pm on the maintainer's word, 2026-11-26) built nine
of its known issues and residuals in 0.9 instead, RM454, RM458 and RM461 to RM467, and the cut was redone. RM470,
found by the redone cut's network gate, was folded in on the maintainer's word ("merge gkm into 0.9.0 if built"). The
upgrade note is [INTEGRATION_0_9.md](history/INTEGRATION_0_9.md). Publishing to PyPI is the maintainer's, and the tag
`v0.9.0` follows it; 0.8.10 was published and tagged first, and `0.9` merges into `main` after the consumers' trial.

- **Versions and floors (one number per cut):** format changed (`parse_release`, `is_whole_build`), so all three packages are `0.9.0`,
  the compiler for its floor alone (its source did not change). Every intra-workspace floor is `>=0.9.0`; **the
  enricher floors format at 0.9.0 because it imports `parse_release`**. No third-party floor moved. `uv lock` moved
  the three workspace versions and gained the optional `polars-runtime-compat` the new `compat` extra names. PyPI's latest at the cut is 0.8.10 for all three.
- **No old-reader break.** No new warning code, manifest field, parquet, parquet column, verification reason or
  release-change kind, so a format reader on any 0.8 release reads every module 0.9.0 compiles.
  `rsid_genotype_reads_as_two_events`, which RM449 named for 0.9, was never in its scope and is RM460, in 0.10 (the
  pm, 2026-11-19); RM449's and RM453's sentences keep their borrowed codes.
- **The release record** (`RELEASE_RECORDS["0.9.0"]`, measured from 0.8.10 at `65cfa25b`, both sides on polars 2.1.0
  and Python 3.14.8, so no toolchain sweep): 22 of 22 reference modules, every axis 0/22. Its evidence quotes the
  measurement of `enrich` (round 2's item B): on five reference examples, online with warm caches, 0.9's `enrich`
  without the new arguments wrote 0.8.10's bytes, clock fields aside; `content_signature` equal in all 10 pairs.
  Since RM466 a test with goldens recorded from `v0.8.10` holds that claim. The compile half was measured again at the
  redone cut, with the same result.
- **Behaviour a consumer may see:** `caches.LANE_STATES` gains `stale` (the registry derives its own states; a reader
  comparing `state == "present"` reads a stale index as not present); a host that shares a `RemoteSnapshots` holder
  closes it after its last lookup (a proxy 422, or a lookup on a closed holder, raises out of `lookup_variant`: the
  host's programming error, never an `unchecked` finding); **cpic's local gene compare now trims**, which can only add
  a match; `EnsemblSettings` refuses a `batch_size` above 200 or below 1 and a `batch_timeout` not above 0, where 0.8
  clamped; `just_dna_enricher.key_compare.KEY_COMPARES` is read by the registry from its release that floors 0.9 (its
  S36), so it stays stable through the 0.9 line. From the rescope: `lane_status` refuses a URL in `locations`
  (`ValueError`); a `publish --dry-run` the gate would refuse exits 0 with `WOULD BE REFUSED:`; Open Targets' reader
  refuses a `parts_read` above `parts_total`; a constraint or gene-metrics lookup finds a gene asked in another case.
- **Known issue** ([INTEGRATION_0_9 § 4](history/INTEGRATION_0_9.md#4-known-issues)): RM459 (with the proxy set and Hugging
  Face off, gene lookups on clinpgx, cpic, drug_labels and civic answer could-not-ask until the registry reads
  `KEY_COMPARES`). The first cut's RM458, RM462 and RM454 were built by the rescope; RM460 is in 0.10's scope.
- **Residuals:** RM459, RM460 and RM469 (RM461's: the pinned-text walk over every module) for 0.10, in
  [ROADMAP_0_10.md](history/ROADMAP_0_10.md), opened at this cut with 0.10's scope and RM468; RM441 takes RM467's
  reason-driven selection. `ROADMAP_0_9.md` closed into [history/](history/ROADMAP_0_9.md), the rescope included, and
  the fifteen items' records are in [ROADMAP_HISTORY § The 0.9 minor](ROADMAP_HISTORY.md#the-09-minor).
  INTEGRATION_0_8 moved to [history/](history/INTEGRATION_0_8.md).
- **The trial rules** (an emerging item goes to the next minor unless a blocker; at most two review rounds) ran for
  0.9 as set on desk #327 and #328. Two review rounds ran, neither found a blocker, and the maintainer made the
  two-round cap the rule for every minor; the first rule is not carried on, and the rescope took its nine back. The
  gate for the redone cut was real runs, not a third review round: every one of the 22 reference modules enriched
  online with warm caches, as shipped and with `resolution.csv` removed, by 0.8.10 and by 0.9.0, then compiled by
  each (176 runs, all exit 0). The enriched trees are equal file for file except the clock fields and
  `verification.json`'s `producer`; `content_signature` is equal in all 44 pairs, and the 13 `artifact.digest` moves
  vanish when 0.9.0 compiles 0.8.10's enriched tree (enrich timestamps carried into parquet cells). The network
  tests ran 45 green and one red, the live ClinVar-GKM manifest check: upstream retired its `v1/1.1` path on
  2026-11-26, which 0.8.10 fails alike. The liaison mapped it, and RM470 fixed it inside 0.9.0; the live check is
  green against `v1/1.2`.

What 0.9 built, item by item, as it landed on the branch:

- **A `compat` extra for a CPU polars' default runtime refuses** (added at the redone cut on the maintainer's word,
  2026-11-26: an Ivy Bridge server with plain AVX only). Polars' default runtime needs AVX2, FMA and BMI2 (not
  AVX-512, which neither runtime needs). `just-dna-compiler[compat]` pulls `polars[rtcompat]` at the core polars
  floor, and `just-dna-enricher[compat]` pulls the compiler's. Polars loads its compatibility runtime first whenever
  it is installed, so no code moved, and the extra belongs only on a CPU without AVX2 (it is slower). A fresh install
  loads `_polars_runtime_compat`; under an emulated Ivy Bridge the whole native stack imports and runs with it, and
  `import polars` dies with SIGILL without it; `test_compat_extra.py` holds the two floors equal.

- **ClinVar-GKM's release line moved to `v1/1.2`, and a superseded line is refused by name** (RM470, folded into the
  cut). ClinVar-GKM froze `v1/1.1` on 2026-11-26: its Parquet manifest answers 404 and its index still answers a
  stale `latest_release`. `clinvar-gkm build` reads `v1/1.2`, whose `allele.parquet` carries typed `expressions`
  and `state` columns in place of the `data` JSON column, and refuses an allele file missing them, naming the
  columns. A line index whose stated `status` is not `current` raises `ClinVarGkmRetired` naming the line and its
  successor, so the currency check withholds rather than reporting October's release; a manifest 404 asks the
  index once and says the same when it explains the 404. The published `clinvar_gkm` snapshot and every reader of
  it were never affected.

- **`LookupClients` and `CLIENT_FIELDS` live in `just_dna_enricher.clients`** (RM404, preparatory). The new module is
  a leaf that imports only the client types it bundles, so `enrich` can import the bundle at module level, which it
  could not while the bundle lived in `lookup`. `lookup.LookupClients` and `lookup.CLIENT_FIELDS` still import, as
  the same objects.
- **`just_dna_format.snapshot.parse_release(data, *, source="release.json")`** (RM430, decision 6 and the pm's
  2026-11-17 answer): `release.json`'s bytes or text read into a `SnapshotRelease`, old spellings included, for a
  reader that fetched the record. `read_release` calls it with the file's bytes, so the same bytes give the same
  answer locally and remotely: content that is not JSON or not an object is `None` with a warning, and a mistyped
  key is dropped with a warning naming it. `source` names the bytes' origin in those warnings. It takes no path.
  `release_is_unreadable` keeps a private strict reading.
- **`caches.lane_status(lanes=None, locations=None)`** (RM443, S154): a host that hands each lane's resolver the
  path it configured passes the same mapping, `{lane name: path or None}`. A named lane is resolved with that path
  and without loading `.env`, and reports it as `looked_in`; `None` is the lane's own ladder, still without the
  load, so a call naming every lane leaves `os.environ` untouched. Named lanes are read before unnamed ones, so the
  answer does not depend on the order of `lanes`. A key naming no lane raises `ValueError`. Without `locations`
  the call, and `cache status`, answer as before.
- **The split Ensembl release's groups are pulled by the lane** (RM437, S150): `download.ensure_snapshot(groups=…,
  declared_use=…)` pulls the named optional column groups into `groups/<name>/`, each file attested by the
  manifest's sha256, and records each group's `release_id`, files and admitting declaration in the pull record.
  The names come from the manifest's `groups` (now typed, `SnapshotManifestGroup`); `core` and an unknown name are
  refused before any download. Each group is gated by its licensor's terms (`licensing.snapshot_group_terms`, one
  constant per licensor: `ENSEMBL_TERMS`, the new `CADD_TERMS`), so CADD is refused under a commercial use and
  skipped under an unstated one, and an unknown licensor is skipped quoting its licence. The selection is sticky:
  every later `ensure_snapshot` re-pulls the recorded groups when the core's release moves. Readers take a group's
  path from `locations.ensembl_group_dir`, which raises `EnsemblGroupReleaseError` unless the group's recorded
  release is the core's and its directory holds exactly the files the manifest attests for it. `cache pull --only ensembl --groups NAME[,NAME]` is the command's half: it prints each
  group's outcome, prints a licence refusal as `REFUSED` and exits 1, and refuses `core` and `--groups` beside any
  other lane (`cache_commands.GROUPS_NEED_ENSEMBL_ONLY`; no `--only` selects every lane) before any lane runs.
- **`download.ensure_opentargets_snapshot`** (RM412): the Open Targets lane's pull, public beside its siblings. The
  0.8 line's `_ensure_opentargets_snapshot` is gone (a leading underscore carried no contract); `CACHE_LANES` and
  `cache pull` reach the same function.
- **`opentargets publish` and `clinvar-gkm publish`** (RM412): a snapshot already built, sent to the lane's repo
  without a rebuild, through the call `cache rebuild --publish` makes. Each takes `--repo`, `--message` and a
  `--dry-run` that rehearses (the plan and the orphan check), as its siblings do. Both lanes published only through
  `cache rebuild` in the 0.8 line.
- **A partial snapshot is refused at publish** (RM412): `upload.plan_reference_snapshot`, which every snapshot
  publish and rehearsal goes through, refuses (`SnapshotNotPublishable`) a snapshot whose `release.json` records a
  dataset with `parts_read` below `parts_total`, such as an `opentargets build --parts N` test build, naming both
  numbers, before the repo is read. A record without those counts is not refused. A `release.json` present and
  unreadable is refused at the same point: one that does not parse or is not a JSON object, and a `parts_read` or
  `parts_total` that is not a map of datasets to whole numbers (`"1"`, `1.5`, `12.0`, `true`, and a dataset's
  `null`, over which the lenient read dropped the whole map and let a short dataset beside it publish), each quoted.
  A count below zero and a `parts_total` of 0 are refused as well, each in its own words; a `parts_read` of 0 is a
  count the partial-build check reads. An absent record, absent counts and a `null` in place of a whole map are not
  refused by this check. `opentargets._part_counts`' docstring now says what the lenient read does: a per-dataset
  `"1"`, `1.0` or `true` reads as 1 there, and the publish gate is where a wrong kind is refused.
  `opentargets publish` and `clinvar-gkm publish` also warn on a snapshot with no release label, as
  `mitomap publish` and `strchive publish` do.
- **`cache rebuild --dry-run --publish --rehearse-download`** (RM412): downloads and builds each lane for real into
  `<out>/<lane>`, as a run without `--dry-run` does, then rehearses the upload instead of sending it; the inverse of
  RM411's dry run, which takes nothing and is unchanged. Without both `--dry-run` and `--publish` the flag is refused
  before anything runs (exit 2, `cache_commands.REHEARSE_DOWNLOAD_REFUSAL` plus the missing flags).
  Its help states the limit: the prediction is the dry run's, so an adapter that refuses on its own inputs (ACMG
  with no workbook, PharmVar with no key) reads `rehearsing:` and then `not run`.
- **`enrich(..., clients=None, sequences=None)`** (RM404, S133, S157): a host hands the run its `LookupClients`
  bundle and its `SequenceProxy`, so parallel runs share one pace and one reference. The run reads the bundle's
  `ensembl`, `gnomad`, `grch37` and `eutils`; `resolver=`, `gnomad_client=` and `grch37_client=` still win over the
  field. The NCBI client is wrapped in the run's own once-per-record wrapper (RM398), and **no client the caller
  gave is closed by the run**; an unset field is built and closed by the run and never stored on the bundle. A
  passed proxy is the only GRCh38 reference source the run reads (the reference check, left-alignment, the minter
  and the anchor base of the resolver the run builds; a resolver the caller gives keeps its own, and the
  wrong-build diagnosis reads GRCh37 through `grch37`). Under `offline=True` it is not used, and the run warns once
  (`orchestration.OFFLINE_OUTRANKS_SEQUENCES`). With neither argument a run writes the same bytes as before: measured against `main`'s 0.8 code on five reference examples offline (only `verification.json`'s clock differs), and held by a test that a call naming each new argument as `None` writes what a call leaving them out does.
- **`ensembl.BatchResolver` and `ensembl.RsidAnswer`** (RM404, RM401's capability published): an injected resolver
  with `resolve_rsids_batched(rsids)` is asked in batches. The 0.8 line's private `_BatchResolver`, its
  `_resolve_rsids` and `_Answer` are gone; `_RestBatchWitness` stays private. **`EnsemblSettings.batch_size`**
  (default 20) and **`batch_timeout`** (default 120 s) replace the fixed module constants, and a `batch_size` above
  Ensembl's ceiling of 200 raises `ValueError` when the settings are built, where 0.8 clamped it silently. So do a
  `batch_size` below 1, which the read site no longer clamps to 1 (1 itself is the off-switch, one GET per rsID),
  and a `batch_timeout` that is not above 0; each refusal is pinned word for word.
- **`SequenceProxy` may be shared across threads** (RM404): its lazy build and its memo are under a lock, the
  remote read outside it. Before, a second reader arriving while the first built the data proxy read `None` and
  memoized it. **It memoizes answers only**: a failed build, a read that raised and a read that came back empty
  are held by the run that saw it, through a private view of the proxy per run (`enrich`,
  `verify_reference_alleles`, the minter and the drafters), so a run asks each failed read once and a failed
  build once, and a later run sharing the proxy asks again; `EnsemblResolver`'s own proxy, which a shared
  resolver carries across runs, holds answers only. Before, one run's failure lasted the proxy's life.
  The memo is bounded at 262,144 reads, least recently used out first. `EnsemblResolver` builds its own anchor
  reader once, lazily, under a lock of its own, so threads sharing one resolver no longer each build one.
- **`just_dna_enricher.remote.RemoteSnapshots`** (RM430, S145 asks 1 to 3): the remote half of a lane's read order,
  the registry's proxy and then Hugging Face, for a box with no local snapshot. **Off unless a caller holds one**:
  a new `LookupClients` field, `snapshots`, that nothing builds lazily, so every existing call reads and fetches
  exactly what it did. `lookup(lane, table, keys)` answers the proxy's contract on both routes (identifier keys,
  ORed within a column, ANDed across, `chrom` with `start` paired) as a `RemoteAnswer(rows, route)`, whose `route` is a
  `RemoteRoute(route, release, served_from, revision)`. The proxy is `proxy_url=`, else `$JUST_DNA_SNAPSHOT_PROXY_URL`, unset by default; it is
  asked in requests of at most 100 values and one chromosome, a truncated reply is halved down to one key, and it
  falls through to Hugging Face on a 429, 503, 504, 404 `lane_not_available`, a timeout or a connection error.
  Hugging Face is read through duckdb's `httpfs` at the commit `main` names at the lane's first read, one
  connection per lane per holder, the release label from `release.json` (Ensembl: `manifest.json`), and an
  Ensembl position opens only that chromosome's file. `httpfs` is loaded with auto-install off, so it has to be
  installed ahead of time. Eligible lanes: `ensembl` (by position only), `clinvar`, `constraint`, `clinpgx`,
  `cpic`, `drug_labels`; a gated lane goes through `check_declared_use` first. Every could-not-ask is
  `remote.SnapshotRouteUnavailable` (`lane`, `route`, `cause`); a wrong request is `ValueError`. CI installs
  `httpfs` before the suite; a test that reads over HTTP through duckdb skips where it is not installed.
- **`lookup_variant` reads a lane remotely when its `clients` hold `snapshots`** (RM430), in the local snapshot's
  place and before live Ensembl REST, never under `offline=True`: Ensembl by position, ClinVar by rsID, position
  and for the clinical calls. `VariantHint` gains `routes: dict[str, RemoteRoute] | None`, set only for lanes
  answered remotely. The ClinVar and Ensembl readers' queries now run one body over the local glob and over a
  remote answer's rows (`lookup_loci` and `lookup_clin_sig` keep their signatures and stay local). A route that
  could not be asked is a `warning` finding, never an empty answer; `lookup.py` catches
  `SnapshotRouteUnavailable` before `duckdb.Error`, held by an AST walk.
- **`opentargets.lookup_variants` and `opentargets.lookup_consequences`** (RM431 ask 6, S145): Open Targets'
  public keyed functions. `lookup_variants(reference, positions)` reads the allele table by chrom + position (never
  by `variant_id`) and answers `{(chrom, position) as asked: [rows]}`; `lookup_consequences(reference,
  variant_ids)` answers each id's consequences and credible-set memberships, every row tagged with its `table`.
  Plain dicts, in duckdb; an unreadable snapshot raises `OpenTargetsError`. `opentargets` is now remote-eligible
  (`remote.REMOTE_LANES`): tables `variants` (by `chrom` + `start`), `consequences` and `credible_set_members` (by
  `variant_id`), and the same SQL reads a remote answer's rows as the local files.
- **`civic_draft.lookup_genes` and `civic_draft.lookup_rsids`** (RM431 ask 5, S145): CIViC's keyed functions,
  beside the raising reader and with its semantics (an absent or unreadable snapshot raises `CivicDraftError`;
  the refutation check keeps its skipping reader). Read in duckdb, keyed as asked; a gene is compared by
  `gene_key`, an rsID as the snapshot spells it. `civic` is now remote-eligible (table `civic`, by `gene` or
  `rsid`), one SQL body over the local file and a remote answer's rows. A gene compares by `gene_key` on every route
  (`key_compare.KEY_COMPARES`, below).
- **`clinvar_gkm.lookup_variants` and `clinvar_gkm.lookup_rsids`** (RM431 ask 5, S145): ClinVar-GKM's keyed
  functions, in duckdb, beside `ClinVarGkmWitness.load` (which stays the polars loader): every placement at a
  position or under an rsID, keyed as asked; an absent or unreadable slice raises `ClinVarGkmError`.
  `clinvar_gkm` is now remote-eligible (table `clinvar_gkm-indels`, by `chrom` + `start` or `rsid`), one SQL body
  over the local file and a remote answer's rows. The VRS id stays a local key: it is not one of the registry's.
- **`clinpgx.lookup_rsids` and `clinpgx.lookup_genes`** (RM431 ask 5, the pm's reading 4, S145): ClinPGx's keyed
  functions, in duckdb, beside `load_snapshot` (which stays the whole-table loader): every annotation row under an
  rsID or naming a gene (a member of the `;`-joined `gene` cell, by `gene_key`), keyed as asked; an absent or
  unreadable snapshot raises `ClinPgxEnrichmentError`. One SQL body over the local file and a remote answer's rows
  (table `annotations`, by `rsid` or `gene`). A gene compares member by member, by `gene_key`, on
  every route (`key_compare.KEY_COMPARES`, below).
- **`drug_labels.lookup_genes`** (RM431 ask 5, the pm's reading 4, S145): the drug labels' keyed function, in
  duckdb, beside `load_drug_labels` (unchanged): every label naming a gene (a member of the `genes` cell, by
  `gene_key`), keyed as asked, every column; an absent snapshot raises `DrugLabelUnavailable`, an unreadable one
  `DrugLabelError`. One SQL body over the local file and a remote answer's rows (table `drug_labels`, by
  `genes`). A gene compares member by member, by `gene_key`, on every
  route (`key_compare.KEY_COMPARES`, below).
- **A group re-pulled under its recorded declaration says which one** (RM437 follow-up, the pm's reading 1): the
  pull record keeps when each group's use was declared (`declared_at`, `download.PULL_RECORD_DECLARED_AT_KEY`),
  and a re-pull or skip gated by the recorded use rather than the call's logs `under the use recorded for it,
  <use>, declared <when>; this call states none`. A call stating its own use records a new time, a pull under
  no stated use records none, and a record without the key says the time is not stated
  (`download.DECLARED_AT_UNRECORDED`).
- **The Ensembl rsID index, a derived local lane** (RM431 ask 4, S145, RM405's local half): `ensembl_rsid_index`,
  rsID → (chrom, start) over the split core, sorted by rsID (`data/ensembl_rsid_index-<bucket>.parquet`, columns
  `rs`, `chrom`, `start`). Built only by `cache rebuild --only ensembl_rsid_index` through
  `ensembl_rsid_index_build.build_rsid_index`, never by a pull, so `enrich(download=True)` pays nothing; not
  published and not remote-eligible. Its `release.json` pins the core (`parents.ensembl`: the manifest's
  `release_id` and a digest of its attested files, `core_pin`). `resolver.lookup_loci` by rsID reads it first when
  it pins the core it was handed, then reads the core only at the positions found; an index of another core is
  refused with a warning naming the rebuild, and the core is scanned. Measured on the 2026-07-13 release: 6,074 MB,
  2,524 s to build; one rsID in 0.15 s against 6.2 s scanned. New: `locations.ENSEMBL_RSID_INDEX_SUBDIR`,
  `ENSEMBL_RSID_INDEX_CACHE_VAR` (`$JUST_DNA_ENSEMBL_RSID_INDEX_CACHE`), `resolve_ensembl_rsid_index_reference`,
  `default_ensembl_rsid_index_cache_dir`.
- **The rsID index is built only when named** (RM431, the pm's reading 2): `cache rebuild --only
  ensembl_rsid_index`. A bare `cache rebuild` (and `rebuild_caches(lanes=None)`) reports it *not run*, and
  `cache prepare` never builds it, named or not, its line naming the build where the lane is read; neither
  pays about 42 minutes and 6 GB unasked. New: `CacheLane.named_only` (the reason, `None` on every other lane)
  and `RebuildRequest.named` (default `True`); `cache status` says it of an absent index.
- **A lookup that scans for want of the rsID index says so once** (RM431, the pm's reading 2): the first rsID
  lookup of a process that finds no index where it looks logs, at `info`, that an index exists and the command
  that builds one there (`No rsID index was found at <place>, so rsIDs in the Ensembl core at <core> are looked
  up by scanning…`). A core with no manifest, which no index could be built from, says nothing.
- **`resolver.lookup_loci(..., *, rsid_index=None)`** (RM431, the pm's reading 5): a host that passes its lanes'
  paths explicitly (the registry's proxy, S154) hands over the rsID index's directory beside the core's. Given,
  it is the only place looked in, never the environment; the index is still read only when it pins the core, and
  the note and the stale refusal name the place passed and say to pass the rebuilt one, not to export a variable.
- **`RemoteAnswer(rows, route: RemoteRoute)`** (RM430 follow-up, the pm's 2026-11-18 finding): an answer's `route`
  is the one `RemoteRoute` record (route, release, `served_from`, revision) rather than a copy of its four fields,
  and `RemoteAnswer.provenance()` is gone with the copy. Settled before 0.9 ships, since a public shape is permanent
  within the major.
- **A wrong request raises out of `lookup_variant`** (RM430 follow-up, the pm's reading 5): a 422 from the proxy, an
  unknown lane, table or column, or a closed holder raises the holder's `ValueError` through `lookup_variant`,
  where it used to become an `unchecked` warning finding. It is wrong on every route, and the finding reported a
  caller's or our own defect as an outage. A route that could not be asked is still a finding.
- **`RemoteSnapshots.close()` waits for the lookups in flight** (RM430 follow-up, the pm's 2026-11-18 finding): it
  takes the holder's lock, refuses every lookup from then on with `ValueError` (`remote.HOLDER_CLOSED`), and closes
  its clients and connections only once the lookups already running have finished. Before, a `close()` racing a
  lookup closed the proxy's client under it and the lookup's next request leaked `httpx`'s `RuntimeError`.
- **An AST walk holds that only `remote.remote_url` hands duckdb a URL** (RM430 follow-up, the pm's 2026-11-18
  finding): the test fence's duckdb case wraps that one function, so the walk is the fence's own guard. No duckdb
  call in the enricher carries a URL literal, no module but `remote` loads `httpfs` explicitly, and in `remote`
  duckdb reads a file only through SQL and every `read_parquet` binds files that `_file_url` built through
  `remote_url`. Its limit: duckdb autoloads `httpfs`, so outside `remote` only URL literals are seen. Each rule is shown failing on a sample.
- **The remote compare is the local compare, on every lane** (RM430 follow-up, the pm's 2026-11-18 placing of the
  `;`-joined cell): Hugging Face compared a key with the whole cell exactly, so a gene in another case (CIViC,
  ClinPGx, cpic) or inside a joined cell (ClinPGx 399 of 16,117 rows, the drug labels 361 of 1,433) was answered
  locally and missing remotely, with nothing said. New: the leaf module `key_compare`, with `KeyCompare`
  (`fold`, `separator`; `key`, `members`, `predicate`, `parameter`, `exact`, `described`), `EXACT`, and
  `KEY_COMPARES` (lane → table → column), the one registry the local SQL of `clinpgx`, `drug_labels`,
  `civic_draft` and `cpic` is now built from, read with `lane_compare`; `remote.RemoteLane.compares` (the lane's
  entry, derived from its name), `.compare()` and `.proxy_compares()`, carrying the same objects to the holder. The registry's proxy compares a whole cell
  exactly, so a key a lane folds or splits is not sent to it and Hugging Face answers it (route `hf`); with
  Hugging Face off that is could-not-ask, saying why. cpic's local gene compare also trims (`lower(trim(gene))`),
  as every other folded compare does, and `partner_genes` reads it in both its queries. One walk over `REMOTE_LANES`, local against remote on Hugging Face and
  again behind a `MockTransport` registry, holds it; the three strict `xfail`s in `test_remote_keyed_lanes.py` are
  passing tests.
- **`lookup_variant(..., rsid_index=None)` and `enrich(..., rsid_index=None)`** (RM431, the pm's 2026-11-18
  reading 1): the rsID index's seam on every entry point that reads the index, beside `ensembl_cache`, since the
  registry's hints call `lookup_variant` and its enrich step calls `enrich`, neither `lookup_loci`. Each passes
  it down to `resolver.lookup_loci(..., rsid_index=)`, with its semantics: given, it is the only place an index
  is looked for, never the environment; `None` keeps the lane's ladder.
- **The negated key compare treats a `NULL` cell as no match** (review round 1, item 10):
  `KeyCompare.predicate(column, negated=True)` is true only where a stated cell answers to no key, as cpic's
  `lower(gene) <> ?` read it before the shared predicate. `CpicSnapshotClient.partner_genes` no longer lists `None` as a
  partner when a recommendation row states no gene.
- **`SCHEMAS.md` says one thing of a mistyped `release.json` key** (review round 1, item 9): `read_release`'s
  paragraph said such a key made the record `None`, beside the 0.9 sentence that it is dropped. The code drops the
  key and reads the rest (`test_parse_release_drops_a_mistyped_key_with_a_warning_as_read_release_does`); both
  sentences now say so.
- **A batch setting set after the settings were built is refused where it is read** (review round 1, item 8):
  `EnsemblSettings` is a mutable dataclass, so `settings.batch_size = 0` after construction passed the check and
  `resolve_rsids_batched` yielded no answer for any rsID, saying nothing. The batched read now runs the same check
  before any request, raising the construction's `ValueError` word for word, for `batch_size` at either end and for
  `batch_timeout`.
- **An rsID index pin with a file of unstated size or sha256 is withheld** (review round 1, item 7):
  `ensembl_rsid_index_build.core_pin` hashed a missing sha256 as `""`, so two cores alike in release, paths and
  sizes but not in bytes pinned alike and an index of one was read beside the other. It now answers `None` for such
  a manifest (a core it cannot pin is scanned), and `build_rsid_index` refuses naming the files. A fully stated
  manifest pins exactly as before, so an index already built stays current.
- **Every hand-kept typed column list is held to its builder's schema** (review round 1, item 4,
  `@registry-completeness`): the lists a remote answer's rows are typed by (Open Targets' three, ClinVar's and
  Ensembl's read subsets, beside CIViC's, ClinPGx's, ClinVar-GKM's and the drug labels') are found by an AST walk
  over their call sites and each is compared with what its builder writes; `lookup`'s table per link is held to
  `remote.table_name` of the lane's files. New: **`CacheLane.ensure_takes_declared_use`** (`True` for `ensembl`
  only), which `cache prepare` and `cache pull` read to pass `declared_use=` to `ensure`, where both compared
  `lane.name == "ensembl"`; `lookup_variant` skips an rsID-only remote ask by `RemoteLane.needs_position`. No
  behaviour moves.
- **A stale rsID index is called stale, never present** (review round 1, item 11, as RM431's reading 3 decided):
  `lane_status` and `cache status` said `present` and `cache prepare` said ready for an index its reader refuses
  because it pins another core. `LANE_STATES` gains **`stale`**, `LaneStatus` gains **`stale`** (the reason), and
  `CacheLane` gains **`stale_reason`**, which `ensembl_rsid_index` states with the reader's own verdict, so the
  three agree. `cache status` prints `stale` with the reason and the rebuild where a reader looks; `cache
  prepare` leaves the index as it is and reports it *unavailable* (`ready=None`, `stale: …`). Each parent is
  read where this call resolved it, `locations` included, so a call naming every lane still loads no `.env`. A
  core on disk that cannot be pinned is stale too; a core that is gone is no moved parent, and the index stays
  `present`. The reader's refusal now logs that same reason, where it said "it pins R; the core is R" of a core
  of one release over other files. `cache status` prints every state in
  its own word, which a walk over `LANE_STATES` holds.
- **`mitomap_miss` is called stale over a moved parent too, and every derived lane must say so** (RM431, placed by
  the pm, 757f5e32): the increment declared its parents but no `stale_reason`, so `cache status` called it present
  while `draft` warned its ClinVar or MITOMAP parent had moved. It now states `stale_parents`'s verdict ("the clinvar
  parent has moved since this increment was built (pinned …, now …); rebuild it with `just-dna-enricher mitomap
  miss`"); a parent that is gone leaves it present. A walk over `CACHE_LANES` holds that every lane with `parents`
  declares a `stale_reason`.
- **A pull record present but unreadable is refused, never read as no groups** (review round 1, item 3, RM437):
  `locations.pulled_groups` answered `{}` for a record that was not JSON, not an object or held a malformed
  `groups`, so the next pull rewrote it without them and the sticky selection ended unsaid, and a record that was
  not UTF-8 raised `UnicodeDecodeError` past the documented type. It now raises `EnsemblGroupReleaseError`
  naming the record and the remedy, through `ensembl_group_dir` too; an absent record is still `{}`. A pull
  repairs it rather than stopping: `ensure_snapshot` moves it aside under a dated name, writes a fresh record
  naming the lane's repository and the core files the cache's manifest attests (review round 2: an empty list
  read as a finished pull and returned a short cache whole), and pulls with this call's groups, warning that the selection is lost and which
  repository it assumes (the pm, cf12e864; without a record the cache read as a local build, never pulled again). **The manifest's group records are read group
  by group and field by field**: a group field of a kind not typed here (`default: "auto"`) failed the whole
  `manifest.json`, losing the core's release, coverage and rsID-index pin; now that field reads as unstated with a
  warning said once per process, a record that is not an object keeps its name, and an unread licence never
  admits. A remote
  `release.json` keeps the local reader's leniency, by design.
- **A proxy 200 is read through one strict model of the registry's reply** (review round 1, item 1, RM430,
  `@client-exception-contract`'s fourth leg): a reply missing `truncated` was taken as a whole answer, a row that
  was not an object reached the readers and raised `AttributeError` out of `lookup_variant`, and a reply for
  another lane or table was taken for the one asked. Each is now could-not-ask on the proxy with no fall-through
  (`SnapshotRouteUnavailable`, `a 200 that is not a lane reply (…)` or `… not the reply asked for: …`), as is a
  `truncated` of the wrong JSON kind; a `release`, `revision` or `served_from` of another kind is withheld, and a
  field the registry adds later is ignored. One walk over
  `REMOTE_LANES` feeds the proxy each malformed body.
- **A request over the proxy's per-request limit goes to Hugging Face** (review round 1, item 6, RM430): a lookup
  whose columns besides the one split already held 100 values (100 rsIDs and 100 variation ids) raised
  `ValueError`, the wrong-request channel, so Hugging Face, which has no such limit, was never asked. The proxy is
  now passed over before any request, as for a folded key; with Hugging Face off that is could-not-ask naming the
  limit.
- **`rsid` is declared in `KEY_COMPARES`, so the holder reads an rsID as the local reader does** (review round 1,
  item 5, RM430's class fix missing a key): CIViC's, ClinPGx's and ClinVar-GKM's keyed functions read `RS334` and
  `334` as `rs334`, but the holder compared the key exactly, so a raw rsID answered locally and was missing
  remotely; the equal-answers walk could not see it, since it asked the holder through the readers' private key
  builders, which did the reading. New: `KeyCompare.rsid` and `KeyCompare.cell_exact`; the holder reads each key
  as its compare does before any route, so the proxy, which compares a cell exactly, is still asked for an rsID.
  The three readers read an asked rsID through the registry's compare (the cell still compared with a plain `IN`,
  which prunes), the private key builders are gone, and the walk asks
  the holder with raw keys.
- **Every warning and log text 0.9 adds is pinned by its stable fragment** (review round 1, item 2,
  `@warning-text-is-api`): one walk (`test_every_new_text_is_pinned.py`) over the 30 texts the diff added to a
  logger, a `Finding` or a `warnings` list holds that each module still says its fragment, that an `assert` in
  the test file each entry names says it, and that `remote`, `key_compare`, `ensembl_rsid_index_build` and `clients` emit nothing
  the list does not name. Fifteen were unpinned, each now asserted where it is emitted: the holder's pin, answer,
  pass-over and fall-through lines, two replies stating two releases, an unreadable Hub manifest, the clinical
  call that could not be asked remotely, the group pull's, removal's and failed re-pull's lines, the rsID index
  build's progress, and the stale-index refusal's head. The holder no longer logs "asking Hugging Face" when
  Hugging Face is off.
- **A named group already current is not gated again** (review round 2, D, RM437's reading 4,
  `@acquisition-gate-is-not-a-read-gate`): the preflight ran `check_declared_use` before asking whether the group
  needed a fetch, so `cache pull --only ensembl --groups cadd --use commercial` over a current CADD group raised
  `LicenseRefusal` though nothing would be taken. The currency check (recorded at the manifest's release, every
  attested file there at its size) now comes first, in the preflight and the pull alike; a named group that must be
  fetched under a use its terms refuse still raises before any download, except during a release transition
  (known issue C): current at the cache's release, it is gated by the pull after the core is refreshed, and still
  refused before any of its own bytes move.
- **A text said once is a warning the pinned-text walk sees** (review round 2, E): the walk read logger calls,
  `Finding`s and `warnings` lists, not `locations._warn_once`, the helper 0.9 added for the manifest's group
  warnings. It reads it now, and since the helper is new in 0.9, every call of it in any module must carry a
  fragment the list names, older module or not; the three it makes today were already listed and pinned.
  Exception texts stay out of the walk: a caller catches an exception by its type, not its words.
- **A proxy answer's `served_from` is withheld when any reply leaves it unstated** (review round 2, F, RM430, the
  house algebra): it joined the values its replies stated and dropped the replies stating none, so `local` beside
  an unstated reply read as `local`, a definite source from an unknown. It is now `None` there. Where every reply
  states its place and they differ, the places are still joined in sorted order (the pm, dfd94ccf): each served
  its part, so a set of places is true where a single release is not. It reaches `VariantHint.routes` on every
  lookup the proxy answers in more than one request.
- **The remote Ensembl link withholds the rsID's placement, as decided, and a test says so** (review round 2, G,
  RM431 ask 4): Ensembl is asked remotely by position only, and one position cannot say every locus a
  multi-place rsID has, so its rows there give rsID candidates and no locus, and ClinVar, asked next by rsID,
  places it. No code changed; the test is red if the link passes the rsID to its reader.
- **A group file the manifest states no size for gets its own refusal, naming the publisher** (review round 2, H,
  RM437, `@answered-is-not-absent`): `ensembl_group_dir` called it missing or of another size and said to re-pull,
  but no pull can fetch a file the manifest attests no size for (`_fetch_parquet` refuses it), so the remedy
  could not clear the refusal. It now says the manifest states no size for it, that a re-pull cannot clear this,
  and that the snapshot's publisher must state each file's size: eight refusals, one sentence each. Latent:
  the published manifest states every size. The reader's arm is reached only where the record says the group's
  pull finished; a pull from a hub manifest stating no size still downloads the file, refuses it in
  `_fetch_parquet` ("Re-run the pull"), and leaves the reader saying the pull did not finish, both remedies a
  re-pull cannot meet. That pull-side half is left for 0.10.
- **The sequence proxy's failed-build warning says what happens** (review round 2, I, RM404): it said
  sequence-dependent work "is skipped this run", but a proxy remembers no failure, so read outside a run's view
  it builds again at its next read. It now reads `Could not reach the sequence service at <uri> (<error>); this
  read returns no bases, and the build is retried at the proxy's next read.`, then what the missing bases cost
  (an indel's VRS id unminted, the reference-allele check not made) and that a run's view asks for the build
  once per run; the same prefix, pinned with the 0.9 texts.
- **RM430's remote reads state what they read** (RM461, the rescope). `RemoteRoute.release_unreadable`
  carries the proxy's boolean about its copy of `release.json`, when every reply of a split lookup states the
  same one; missing, malformed or disagreeing flags, and the Hugging Face route, give `None`. A proxy lookup is
  split along the column holding the most values (`start` on a tie), not always along `start`. `lane_status`
  refuses a URL in `locations`, also one a `Path` already collapsed (`hf:/…`), with `ValueError` naming the
  `RemoteSnapshots` holder: status stays a question about the local disk. The pinned-text walk over every module
  is not built: it needs a registry of the texts already emitted (387 in 64 modules), placed in 0.10.
- **`sequences.held_by_one_run(proxy)`, the per-run view of a `SequenceProxy`, is public** (RM463, the rescope). A
  run calls it once and hands the view to every reader, so a failed build or read is asked once per run while
  answers stay shared; wrapping a view again returns it. The six readers that imported the private name use it,
  the window and anchor helpers take the view's bound read, and the private name is gone. An AST walk over the
  installed package refuses a reader that selects a proxy's `subsequence` or `proxy` before taking the view.
- **A named Ensembl group is checked against the release the pull provisions** (RM458, the rescope; was 0.9's
  known issue C). The core's pull stages the hub's `manifest.json` and `release.json` beside the cache, and the
  group selection (an unknown name, a forbidding use, a group already current) is judged against that staged
  manifest before any core or group byte moves; when the pull keeps the core (a local build, a cache served
  through an outage), against the cache's own. A release transition that drops or relicenses a group now refuses
  before the core is refreshed, never after. The private hub-manifest read beside the pull is gone.
- **`lookup_variant` asks remote ClinVar twice at most, not three times** (RM462, the rescope). The position
  reply (the question's position and the rsID's placements, read together) also answers the clinical calls at
  the resolved alleles, so a question with an rsID and a position makes one rsID read and one position read,
  over the proxy or Hugging Face alike. One request is not possible: the registry's proxy matches every column
  it is given, and a single Hugging Face read of both questions would lose the keyed row-group pruning.
- **`enrich` given none of 0.9's new arguments is tested to write 0.8.10's bytes** (RM466, the rescope). A
  fixed offline input reaching the Ensembl snapshot, the ClinVar witness, dbSNP and the sequence is enriched
  under a fixed clock, and the written tree is compared byte for byte with goldens recorded from `v0.8.10`
  (`assets/enrich_v0_8_10/`); `verification.json`'s `producer` is the one field substituted, the running
  release for 0.8.10. This replaces the cut's one-off measurement.
- **`just_dna_format.snapshot.is_whole_build(record)`** (RM465, the rescope): whether every dataset a
  `release.json` names was read in full, `None` when its part counts cannot say, and `ValueError` for a count
  that is not a whole number or a `parts_read` above its `parts_total` (which published as whole before). The
  publish gate calls it on the record as written, and the part-count keys are derived from `SnapshotRelease`'s
  marked fields rather than kept by hand. Open Targets' reader and its builder call it too, so an overcount or a
  malformed count is refused there as well, in both modes, where the reader took `read >= total` as whole; an
  AST walk holds every reader of the part counts to the predicate. `read_release` and `parse_release` take an
  optional `short_reads` that checks the counts as written and collects each short dataset.
- **The four per-lane `publish` commands share one body** (RM464, the rescope): `mitomap`, `strchive`,
  `opentargets` and `clinvar-gkm publish` read and parse `release.json` once and hash and upload those same
  bytes. A rehearsal (`--dry-run`) the gate would refuse prints `WOULD BE REFUSED: …` and exits 0, as
  `cache rebuild --publish` does; a refused real publish exits 1.
- **A re-derive can be scoped to named subjects, and the verify passes to the rows a run wrote** (RM467, the
  rescope; S160). `enrich(rederive_subjects=[...])` (`--rederive-subject KEY`, repeatable) re-asks only those
  `variant_key`s, replacing each subject's loci together, and carries every other recorded row of
  `resolution.csv` byte for byte (quoting, column order and a missing last newline included);
  `EnrichmentResult.reasked` names the subjects whose answers were compared and `rederived` reports what moved
  as `SubjectDrift`. `enrich(verify_written_only=True)` (`--verify-written-only`) runs the row checks over the
  fresh rows only, `verification.json` recording the narrower scope. Both default off, and with neither given
  `enrich` writes what it wrote before. A selection by a declared correction's reach waits for RM441 (0.10).
- **Every keyed snapshot compare in the enricher is declared in `KEY_COMPARES`** (RM454, the rescope). The
  registry now covers the local readers too: Ensembl's `id` (an rsID read as one), ClinVar's `rsid`, `chrom`,
  `gene` and citations, the constraint, MANE, PharmVar, PubMind and Open Targets keys, beside 0.9's remote
  lanes. Gene keys compare by `gene_key` on both sides: the SQL fold is derived from it, Unicode whitespace and
  case folding included, so a cell spelled `\tſLCO1B1\xa0` no longer misses where Python's reading matches
  (it cost about 0.6 s once per process). Contigs fold by the format tier's reading. One walk holds every entry
  against a real fixture key. A constraint lookup now finds a gene asked in another case, and the gene-metrics
  pass indexes the answer by the same key, so an authored `BrCa1` resolves offline against the snapshot's
  `BRCA1` while `gene_metrics.csv` keeps the authored spelling.

## 2026-11-19 — `v0.8.10`: format, compiler and enricher 0.8.10 (a patch, cut from `main`)

The compiler moves for RM453 and RM456, the enricher for RM455. **Format 0.8.10 changes only its release record**
(`RELEASE_RECORDS["0.8.10"]`, which declares RM453's corrected derivation): no vocabulary, model or field moves, so a
reader on `just-dna-format` 0.8.6 or 0.8.9 still reads every 0.8.10 manifest (measured: all 22 reference modules
compiled by 0.8.10 read under both). Asking `needs_recompile(stamp, "0.8.10")` needs format 0.8.10, since earlier
releases hold no record for it. Each intra-workspace floor is `>=0.8.10`: the compiler's `just-dna-format>=0.8.10`, the
enricher's `just-dna-format>=0.8.10` and `just-dna-compiler>=0.8.10`. No third-party floor moved, and `uv lock` moved
only the three workspace versions. Asked for by the registry, whose production upgrade waits on RM453 (the pm,
2026-11-19).

- **What it carries:** RM453 (a mirrored insertion and deletion where no spelling was witnessed `same_event` keeps
  both spellings, under a warning, instead of leaving the rsID row unpositioned; a declared corrected derivation of
  0.8.9's RM449), RM456 (`compile_module` no longer raises on Python 3.13 over a `logs/` directory it may list but
  not search) and RM455 (the pre-0.9 instances of three classes 0.9 fixed in its own code: a pull record that is
  not UTF-8, a batch size below 1, a lane's payload chosen by its name).
- **One `--strict` refusal goes:** 0.8.9's refusal of an rsID row at a mirrored indel site that a witness placed as
  neither spelling (0.8.9's known issue, RM453). Such a row now fills both spellings. No refusal is added for a
  module; a direct caller that sets `batch_size` below 1 on `GnomadSettings`, `EutilsSettings`, `EuropePmcClient` or
  `PmcIdConverterClient` now gets a `ValueError` where it got an empty answer (RM455).
- **No new warning code.** RM453's sentence borrows `rsid_expanded_to_multiple_loci` until 0.9, as RM449's do, and
  `rsid_no_hosting_locus` no longer counts RM449's "neither is filled" sentence, which is gone.
- **New public names, additive (RM455):** `CacheLane.payload_filename` and `net.check_batch_size`, recorded as 0.8.4's
  `size_refusals` and 0.8.9's RM446 names were. `resolution.MirroredSettlement.withheld_all`, added in 0.8.9 as the
  return of a private helper, is removed, since no settlement leaves a row unpositioned any more.
- **Release record** (`RELEASE_RECORDS["0.8.10"]`, measured from 0.8.9, both sides on polars 2.1.0 and Python
  3.14.8): over the 22 reference modules, a measured zero on every axis. The one example RM453 bears on,
  `pathogenic_clinvar`, records `same_event` at its mirrored site, which both releases read alike. A second sweep,
  the same two compilers over `v0.8.8`'s spec of that module with `rs80356821`'s two `placement_verdict` cells set
  to `unplaced` (as an offline `enrich` writes them), measures the correction: the row goes from unpositioned to
  both spellings, so `weights.parquet` and `annotations.parquet` gain a row, `stats.weights_rows` and
  `compilation.resolution_subjects` go 336 → 337, `compilation.expanded_keys` 9 → 10, `compilation.expanded_rows`
  18 → 20 and `compilation.fully_resolved` false → true; `content_signature` does not move. The record declares those
  as RM453 corrections scoped on `compilation.expanded_keys`, and RM453's sentence as an addition.
- **After upgrading:**
  1. Raise all three floors to `>=0.8.10`.
  2. **Recompile a module 0.8.9 compiled without `--strict` that carries an RM449 sentence saying "neither is filled
     and the position remains unset".** That row has no position, so no subject matches its claim; under 0.8.10 it
     fills both spellings and says so under RM453. `needs_recompile(stamp, "0.8.10").declared_for(manifest)`, on
     format 0.8.10, keeps the correction for every module whose manifest carries `compilation.expanded_keys`; the
     reach is narrower. A module 0.8.9 compiled under `--strict` cannot carry it (0.8.9 refused the row), and one
     0.8.9 refused can now be compiled.
  3. **No re-derivation is needed for RM453.** The fix is in the compiler and reads only the recorded verdicts. Since
     `v0.8.9` the enricher changed only RM455's bookkeeping, so a table re-derived under enricher 0.8.9, online or
     offline, resolves the same as one under 0.8.10 and can be reused.
  4. Where RM453's sentence fires and the rsID row is about one of the two events, replace it with a row authoring
     that event's coordinate and re-run the enricher so the table files it.
  5. Nothing to do for RM455 or RM456, beyond a `batch_size` below 1 in a direct caller's settings, which now refuses.

## 2026-11-19 — RM456: `compile_module` no longer raises on Python 3.13 over a `logs/` directory it may list but not search (patch, compiler only, cut as `v0.8.10`)

Under a `logs/` subdirectory that may be listed but not searched (mode `0o444`), Python 3.13's `pathlib` raises
`PermissionError` where 3.14 answers `False`, and `discover_logs` let it escape `compile_module`. That directory is
named unreadable as RM348 promised, on both versions now, and the names under it are skipped; a name that cannot be
stat'ed for any other reason is named itself. CI on `main` (py3.13, Linux) had been red on this since 2026-11-05.

## 2026-11-18 — RM455: the pre-0.9 instances of four classes 0.9 fixed in its own code (patch, enricher only, cut as `v0.8.10`)

0.9's review round 1 fixed four error classes in its own code; these are the older instances on `main`, each
fixed in the form 0.9 gave its own. Nothing a module resolves moves.

- **A pull record that is not UTF-8 reads as unreadable, never as a traceback.** `download._pull_record`,
  `locations.pull_record_repo` (and `pulled_from` through it) and `locations.snapshot_record_missing` caught
  `JSONDecodeError` but not `UnicodeDecodeError`, so such a record escaped them. Each now takes its own
  unreadable arm: no record, no repo named, and an unrecorded cache with a warning.
- **A batch size below 1 is refused where it is read.** `GnomadSettings`, `EutilsSettings`, `EuropePmcClient` and
  `PmcIdConverterClient` never checked `batch_size`, and `net.batched` yields no batch for 0, so a client set to 0
  asked nothing and answered `{}`, which every caller reads as no record for any id. Each now refuses it with a
  `ValueError` naming the field (`net.check_batch_size`), when it is built and again by each batched read.
- **A lane's root-file payload is a field, never its name.** `cache rebuild --publish` and its `--dry-run` chose
  the payload a snapshot is checked and uploaded by with `lane.name == "strchive"`. `CacheLane.payload_filename`
  now states it for `strchive` and `acmg`, a test holds it equal to what each lane's resolver finds, and an AST
  walk refuses a `lane.name` compared with a literal anywhere in the enricher.
- **Not here:** `mitomap_miss` calling itself present over moved parents. `main` has no stale state for any lane;
  that one is fixed with RM431 on 0.9.

## 2026-11-18 — RM453: a mirrored site where no spelling was witnessed keeps both spellings (patch, a declared corrected derivation, cut as `v0.8.10`)

**A correction to 0.8.9, declared (P3).** 0.8.9's RM449 left an rsID row unpositioned where a second source
recorded `unplaced` on both spellings of a mirrored insertion and deletion ("witnessed neither"). But `unplaced`
on every spelling means only that the witness held no counterpart under the rsID. ClinVar files only some
variants, and it files `pathogenic_clinvar`'s `rs80356821` deletion under `rs281864900`, which dbSNP merged
into it. So an offline `enrich` refused that row under `--strict`, where the online table placed it. That is no
evidence for either spelling, the same knowledge as `undecided` or an empty cell. Both spellings now stay filled,
under a warning (borrowed code `rsid_expanded_to_multiple_loci` until 0.9) saying the source asked "placed
neither as the same event". A site where one spelling was witnessed still fills only that one. **What moves:** a
table with `unplaced` on every spelling of a mirrored site compiles that rsID row onto both spellings again, as
before 0.8.9; nothing the enricher writes changes. Compiler only.

## 2026-11-18 — `v0.8.9`: format, compiler and enricher 0.8.9 (a patch, cut from `main`)

The compiler moves for RM447, RM449 and RM451, the enricher for RM446, RM448, RM449's ClinVar drafter and RM452.
**Format 0.8.9 changes only its release record** (`RELEASE_RECORDS["0.8.9"]`, which declares RM449's corrected
derivation): no vocabulary, model or field moves, so a reader on `just-dna-format` 0.8.6 still reads every 0.8.9
manifest (measured: all 22 reference modules compiled by 0.8.9 read under format 0.8.6). Asking
`needs_recompile(stamp, "0.8.9")` needs format 0.8.9, since 0.8.6 holds no record for it. Each intra-workspace floor
is `>=0.8.9`: the compiler's `just-dna-format>=0.8.9`, the enricher's `just-dna-format>=0.8.9` and
`just-dna-compiler>=0.8.9`. No third-party floor moved, and `uv lock` moved only the three workspace versions. Sized
by the pm, 2026-11-18: RM449 first, the silent one, and RM448 beside it; both block three of the registry's
production modules (S158).

- **What it carries:** RM449 (an rsID row's indel genotype is filled on the spelling a second source witnessed, not
  on both events at a mirrored insertion and deletion; a declared corrected derivation), RM448 (online, a witness
  holding one ALT of a multi-allelic indel site no longer withholds the whole site), RM451 (`reverse` no longer
  invents a `resolution.csv` row for a coordinate row the table never filed), RM447 (an allele refusal on a row
  Ensembl REST answered names REST's older dbSNP build and the remedy that reaches it), RM446 (a reused client's
  earlier 410 no longer tells a later run's outage to upgrade) and RM452 (a NULL `start` in the Ensembl snapshot
  places nothing instead of raising `TypeError`). The `pathogenic_clinvar` example gets back its coordinate row
  `11:5226762 C>CAAAG` (RM449's remedy), so its `content_signature` moves; nothing publishes it.
- **No new warning code.** RM449's sentences borrow the existing code of what the row became until 0.9 adds
  `rsid_genotype_reads_as_two_events`: `rsid_no_hosting_locus` where no position is written, and
  `rsid_expanded_to_multiple_loci` (carried) where one or more loci are filled. Until 0.9 a site narrowed to one
  locus counts as an expansion in `warnings_summary`, and the filled arms' sentences sit in `compilation.carried`
  although an authored coordinate row clears them.
- **A new refusal under `--strict`:** an rsID row at a mirrored indel site whose recorded `placement_verdict` places
  neither spelling as `same_event` (an `unplaced` answer from a witness) is no longer filled, and `--strict` refuses
  it as unresolved. A recorded `undecided` on both spellings reads as no verdict and keeps both. RM447 rewords the two
  allele refusals for an `ensembl-rest` row; their pinned phrases stay.
- **New public names, additive (RM446):** `Withholding.retired_met`, `net.retired_mark(client)` and an optional
  `since=` on `net.withheld_reason`. A patch should not add a public name; these are recorded as 0.8.4's
  `size_refusals` was.
- **Known issue, RM453 (for 0.8.10):** an offline re-derivation of `pathogenic_clinvar` leaves `rs80356821`
  unplaced, and `--strict` refuses it; an online one clears it. Offline, ClinVar files that rsID's deletion under the
  retired `rs281864900` (dbSNP merged it into `rs80356821`), so the witness holds no record for it and answers
  `unplaced` on both spellings, which RM449 reads as witnessed neither. The same can happen to any mirrored indel
  site whose ClinVar record carries a merged rsID. It is loud and names its rsID.
- **Release record** (`RELEASE_RECORDS["0.8.9"]`, measured from 0.8.6, the last published compiler, both sides on
  polars 2.1.0 and Python 3.14.8): of 22 reference modules, 21 measured on both sides. `cyp2c9_warfarin_grch37` moves
  `parquet_bytes` (RM451: 12 `pharm_variants` rows' `resolution_loci` null → `[]`, declared an addition) and
  `hboc_palb2` gains two RM449 sentences under `rsid_expanded_to_multiple_loci`; `content_signature` moves on none.
  `pathogenic_clinvar` is **unmeasured**: 0.8.6 refuses its restored row as `Duplicate (variant, genotype)`, the loud
  case RM449 fixes. A second sweep, the same two compilers over `v0.8.8`'s spec of that module, measures the
  correction: two `weights.parquet` rows fewer (`rs80356821` and `rs193922563` lose the mirrored insertion), and
  `stats.weights_rows` and `compilation.resolution_subjects` 338 → 336, `compilation.expanded_keys` 11 → 9,
  `compilation.expanded_rows` 22 → 18 (and `warnings_summary`'s `rsid_expanded_to_multiple_loci` 11 → 20). The
  record declares those four fields and `weights.parquet` as RM449 corrections, scoped on
  `compilation.expanded_keys` (a module that applied a resolution table with rows); RM451's addition states no
  reach, since a header-only table writes its `[]` too.
- **After upgrading:**
  1. Raise all three floors to `>=0.8.9`.
  2. **Recompile the modules RM449 reaches** (`needs_recompile(stamp, "0.8.9").declared_for(manifest)`, on format
     0.8.9, keeps the correction for every module whose manifest carries `compilation.expanded_keys`; the reach is
     narrower, an rsID row whose genotype one position hosts as both an insertion and a deletion). On recompile
     `weights.parquet`, `artifact.digest`, `stats.weights_rows`, `compilation.resolution_subjects`,
     `compilation.expanded_keys` and `compilation.expanded_rows` move; `content_signature` does not. The fill reads
     `resolution.csv`'s `placement_verdict` at such a site, so a table enriched online with the reference read is
     corrected by the recompile alone. A table with no verdict there, or `undecided` on both spellings (an offline
     run, a ClinVar fill, a table written before 0.8), keeps both events and says so; re-derive it online
     (`just-dna-enricher enrich <spec-dir> --rederive`) and recompile. The registry's two published cases are
     `superhuman@2.4.1` `rs766212849` and `thrombophilia@2.0.1` `rs1572088853`.
  3. Where an RM449 sentence fires (each one carries "(RM449)"), the rsID row claims both
     events, or none. If it is about one of them, replace it with a row authoring that event's coordinate
     and re-run the enricher so the table files it; at a mirrored site an authored coordinate row now wins over the
     expansion onto its exact key.
  4. A table re-derived online before this release may lack rows RM448 withheld: a plain `enrich` on 0.8.9 asks
     again for every subject with no row.
  5. Re-derive mirrored indel sites online, not offline, until RM453 ships (the known issue above).
  6. Nothing to do for RM446, RM447, RM451 or RM452. RM451 moves `artifact.digest` on recompile for a module that read
     a table and holds a coordinate row the table never filed; the table `reverse` gives back is the same.

## 2026-11-18 — RM452: a NULL `start` in the Ensembl snapshot places nothing instead of raising (patch, cut as `v0.8.9`)

A snapshot row naming an rsID with no `start` raised `TypeError` in `lookup_loci`, and so did a back-fill probe with a
chrom and no start. The scan now leaves such a row out of the answer. An rsID named only on such rows is said in
one warning, and the next link is asked. The probe gets no candidates. No published release on this machine
carries a NULL start; the RM431 builder met it with a synthetic row. Enricher only; nothing public moves.

## 2026-11-18 — RM451: reverse no longer invents a table row for a coordinate row the table never filed (patch, cut as `v0.8.9`)

`resolution_loci` was null both where a row's own cells answer (RM364's saving) and where the module's table
files nothing under the row's key. So a coordinate row authored after the last `enrich` came back from
`reverse` as a table row rebuilt from its cells, and `compile → reverse → compile` moved `resolution_signature`.
Restoring `pathogenic_clinvar`'s `11:5226762 C>CAAAG` (RM449's remedy) found it, and a two-row module with no
mirrored site shows it too. A module that read a table now writes `[]` there, for a key with no positioned
locus on its build, and `reverse` writes nothing for it. **What moves:** that cell, null → `[]`, so
`artifact.digest` moves on recompile for a module that read a table and holds such a row. Among the
reference examples that is `cyp2c9_warfarin_grch37` (12 `pharm_variants` rows). No value a row states
changes, and reverse gives back the same table. A module that read no table is unchanged. Compiler only; no
column, code or vocabulary moves.

## 2026-11-18 — RM448: a witness holding one ALT of a multi-allelic indel site no longer withholds the site (patch, cut as `v0.8.9`)

Online with the reference read (`verify_ref`), the placement witness (RM267) compared ClinVar's one ALT of a
multi-allelic indel site with Ensembl's other ALT of the same kind and length. Ensembl places `rs1452575772`
as `A>AC,AT` and ClinVar as `A>AC`, so `A>AT` was judged "a different event". The whole locus was withheld,
`A>AC` with it, and the rsID was left with no `resolution.csv` row. The registry's re-derived `pathogenic`
module lost 12 rsIDs this way and `cardio` one (S158). RM267's rule says a different allele is `unplaced`,
never a disagreement. A witness allele that is already the same event as one of the rsID's placed alleles is
now accounted for, and is no counterpart of the others. Those read `unplaced`, and the locus is written. A
witness allele that matches none of the rsID's alleles still withholds, as S117's `rs8176719` does. Offline
runs never hit this, since nothing judges an indel offline. Enricher only; no column, code or vocabulary
moves. A table re-derived online before this release may lack those rows: a plain `enrich` on this
release asks again only for subjects with no row.

## 2026-11-18 — RM449: an rsID row's indel genotype is filled on the spelling a second source witnessed, not on both (patch, a declared corrected derivation, cut as `v0.8.9`)

**A correction, declared (P3).** At one position an insertion and a deletion hold the same allele strings:
`C/CT` is one inserted T on `C>CT` and one deleted T on `CT>C`. The string hosting rule accepted both, so
the fill put an rsID row's claim on both events. Alone, the row compiled under `--strict`, and the claim sat
silently on the event it is not about. Beside an authored coordinate row for the other event, `--strict`
refused with `Duplicate (variant, genotype)`. S158 (the registry) hit 21 such refusals in `cardio`, 25 or more
in `cancer` and 14 or more in `pathogenic`. Its lead found 2 of its 69 published modules carrying the silent
claim (`superhuman@2.4.1` `rs766212849`, `thrombophilia@2.0.1` `rs1572088853`). The fill now reads
`ResolutionRow.placement_verdict` at such a site. It fills the spellings a second source placed as
`same_event` and not the others. Both witnessed: both stay, and a warning says so once
per rsID, in both modes. Neither witnessed: neither is filled, and the row is left unpositioned
(`--strict` refuses it as unresolved). No second source asked at all (an offline run, a ClinVar fill, a table
written before 0.8): both stay as before, and a warning says so. Whatever the witness, an expansion member
re-keyed onto an authored coordinate row's exact `(variant_key, genotype)` is not filled, and a warning names
it: the coordinate row picks its event, which is RM449's own remedy, and never a strict duplicate. None is escalated in 0.8.
**What moves:** an artifact compiled before this may hold the claim on both spellings. The reference
examples move two rows (`pathogenic_clinvar`: `rs80356821` and `rs193922563` now fill only the witnessed
deletion). The ClinVar drafter now writes an indel record with its coordinate, never its rsID alone, so a
new draft cannot pose the question. A re-draft names an older rsID-only indel row as one no current draft
would write.
**No new warning code in 0.8.9; the sentences borrow two (the pm, before the cut).** `warnings_summary` validates
its keys against the closed vocabulary, so a code added in a patch makes a `just-dna-format` 0.8.6 reader refuse
the manifest of every module that triggers it, and an uncoded sentence cannot ship (`findings.classify` refuses a
part-classified channel). Each RM449 sentence takes the existing code of what the row became: no position written
is `rsid_no_hosting_locus`; one or more loci filled (both spellings kept, or one dropped as unwitnessed or under an
authored coordinate row) is `rsid_expanded_to_multiple_loci`, which is carried. The text and its pinned phrases are
RM449's own. Until 0.9, a site narrowed to one locus is counted in `warnings_summary` as an expansion, and the
filled arms' sentences sit in `compilation.carried` although an authored coordinate row clears them. 0.9 adds
`rsid_genotype_reads_as_two_events` and moves these sentences to it. `just-dna-format` stays 0.8.6.
**A recorded `undecided` reads as no verdict (before the cut, the pm).** Where a mirrored site's only recorded
`placement_verdict` is `undecided` (the witness was asked and could not judge, as a run with no reference sequence
writes), both spellings stay, as for a site nobody was asked about, under their own sentence (pinned: "could not
decide whether either is the same event"). Could not judge is not witnessed-neither, so a recorded `undecided` no
longer turns a module that compiled into a strict refusal. `undecided` beside `unplaced` reads as an empty cell
beside `unplaced`: neither is filled. An `unplaced` answer is a witness's, offline too, and still fills neither.

## 2026-11-17 — RM446: a reused client's earlier 410 no longer tells a later run's outage to upgrade (patch, cut as `v0.8.9`)

A withholding client (`EnsemblResolver`, `CrossrefClient`, the PMC clients, `Grch37Client`,
`ClingenAlleleClient`) keeps the first 410 it met as `retired` for its life, and `enrich` and `literature` read that
as the reason a run went unanswered. A caller that reuses one client across runs, which RM404's `LookupClients`
makes the designed path, had run 1's 410 tell run 2's timeout that Ensembl retired the route and that a re-run would
not help. Every 410 is now also counted in `Withholding.retired_met`. A run reads `net.retired_mark(client)` before
it asks, and `net.withheld_reason(client, since=mark)` names `retired` only for a 410 met after that mark. `enrich`'s
live-Ensembl warning and `LiteratureResult.crossref_unanswered` use it. The client's `retired` message is unchanged
and never reset. A host's own client without the counter reads as before. Enricher only and additive: a new
attribute, a new function and an optional argument.

## 2026-11-17 — RM447: a resolved allele refusal names Ensembl REST's older dbSNP build when REST answered the row (patch, cut as `v0.8.9`)

At Ensembl 116, REST serves dbSNP 156, while the same release's VCF dump, which the snapshot is built from, carries
dbSNP 157. Measured over every rsID the reference examples name on 2026-11-17: of the 454 rsIDs both answered, 54
carry alleles in the snapshot that REST lacks, and none go the other way. `rs646776` is one: REST answers `C/G/T`,
while the snapshot and dbSNP 157 carry `C>A,G,T`. REST answers a subject the snapshot holds only when a run has no
snapshot, so such a run records the older set, and `--strict` refuses a correct genotype on it.
`genotype_allele_not_at_locus` and `effect_allele_not_at_locus` on a row whose `source` is `ensembl-rest` now say
the row came from a live link that can serve an older dbSNP build than the snapshot, and give the remedy that
reaches it: `enrich --rederive` on a host where the Ensembl snapshot is provisioned. The phrases
`earlier snapshot release`, `release not recorded` and `--rederive` stay in the text. Rows answered by any other
link read as before. Compiler only; no column, code or vocabulary moves.

## 2026-11-16 — `v0.8.8`: enricher 0.8.8 (a patch, cut from `main`)

Only the enricher changed source since `v0.8.7` (`download.py`), so it alone moves; format and compiler stay 0.8.6 and
are not rebuilt. The enricher's floors stay `just-dna-format>=0.8.6` and `just-dna-compiler>=0.8.6`, and no
third-party floor moved. Sized by the pm to cut at once and alone: a silent wrong answer under a current-looking
label, and sticky, so every day uncut is another cache that never repairs.

- **What it carries:** RM445. A pull no longer places the hub's `release.json` over cached files it kept and nothing
  attests, so old bytes no longer carry the new release's label. `cache pull` and `cache prepare` repair such a cache,
  including one whose label already equals the hub's: a pull record without `release_sha256` (written before 0.8.3),
  and any pulled cache whose files the hub's listing contradicts by size or, up to 256 MiB, by LFS sha256. Neither
  `enrich` nor `cache pull` fetches beside a local build any more; a missing part is reported as could-not-run.
- **A new refusal for a direct caller:** a `release.json` that could not be fetched (a timeout, a 429, a refused
  token) stops a fresh or unfinished pull before anything in the cache moves; before, it read as "the repo publishes
  none". A cache already there is served as it is.
- **Release record:** none, as for 0.8.1 and 0.8.7. The compiler did not change.
- **After upgrading:**
  1. Raise the enricher's floor to `>=0.8.8`; format and compiler stay `>=0.8.6`.
  2. **Before** the first `cache pull`, read each lane's `pull-record.json`: one with no `release_sha256` key marks a
     cache that may have served an older release under a newer label, and so may any pulled cache whose parquet files
     are much older than its record. Modules enriched against such a lane since that record's date may carry old
     answers; re-enrich them after the pull.
  3. Run `just-dna-enricher cache pull` once. It repairs every affected pulled cache; a local build is left alone.

## 2026-11-16 — RM445: a pull never places the hub's `release.json` over files it kept and nothing attests (patch, cut as `v0.8.8`)

A pull of a cache with no pull record and no `manifest.json` kept every whole parquet and then fetched the hub's
`release.json`, so old bytes stated the new release. The cache was then recorded and whole, and every later
`cache pull` read it as current. This machine's ClinVar cache served August data as `clinvar_2026-11-01` that way
(the pm's remote-read trial, finding 8). Now the hub's `release.json` is placed only over files the pull fetched, or
kept because the manifest attests them, or because this repo's own pull recorded that they are the release the repo
still publishes; AlphaGenome's `avi_knots.parquet`, which reconstructs `PHRED` for one release, follows the same
rule. `cache pull` and `cache prepare` fetch an unattested kept file again, as RM420 does for a release that moved,
so they repair. `enrich`'s own pull keeps it (no release is downloaded mid-run) and places no label: the cache
states no release, so its label is withheld rather than false. An unrecorded cache stating a release of its own is
a builder's and is not refetched on either path: left alone with another label (RM420), kept as it is with the
hub's. **A pull never fetches beside a local build** (a `release.json` no pull of this repo placed), on either path:
a build lacking a part the repo publishes, `citations/` say, is left untouched, nothing removed or fetched and its
`release.json` kept, and every run warns that the part could not be reached, naming the remedies (rebuild it with the
part, or move it aside and `cache pull`). Before, `enrich` completed such a build from the hub and labelled the
mixture with the hub's release. A pull's own `release.json` beside files it can no longer vouch for is withdrawn
before the first byte, and the next `cache pull` re-pulls the cache. The record states the digest of the `release.json` the pull placed and `null` when it placed none, so an
`enrich` run over a build no longer makes the next `cache pull` take the build for a pull. A pull fetches
`release.json` first, staged beside the cache, and names it in the record it writes before the first download, so a
resumed pull keeps what it fetched while the hub still publishes that release and fetches it again past a release
boundary. A repo that publishes no `release.json` pulls as before. STRchive's
provisioner keeps no file, so the mechanism does not reach it; it now withdraws an old `release.json` before every
catalogue it moves in, not only on a refresh.

**A new refusal for a direct caller.** `ensure_*_snapshot` (the parquet lanes) now raises the lane's error when the
repo's `release.json` could not be fetched (a timeout, a 429, a refused token: anything but the Hub answering that
nothing is there) and the cache is absent or unfinished; before, that failure was read as "the repo publishes none"
and the pull went on unlabelled. A cache already there that nothing calls unfinished is served as it is, with a
warning, and nothing in it moves, since the question is asked before the manifest is placed. Ensembl's lane, which
publishes no `release.json`, now asks for one on every pull, so an outage of that one request stops its pull too.

**Caches already wrong are repaired by the next `cache pull`.** A finished pull record without `release_sha256` was
written before RM420 (0.8.3), by RM339's pull, which placed the hub's label over whatever it kept. `cache pull` now
re-pulls such a cache even when its label equals the hub's, and keeps re-pulling one whose label differs, as RM420
did. `enrich` still serves a whole recorded cache without the network, this one included, so run `cache pull` once.

**Did an `enrich` run record the new label over old answers?** Possibly, on any machine whose cache carried such a
record, between its pull and this fix; nothing here knows which modules were enriched on one. The marker is the
lane's `pull-record.json` with no `release_sha256` key. Read it **before** running `cache pull`, which rewrites it;
where the key is absent, re-enrich the modules enriched against that lane since the record's date. A cache that 0.8.3
to 0.8.7 completed from no record at all carries the key, so nothing on disk marks it. That cache, too, is repaired by
`cache pull`, which now compares a pulled cache whose label equals the hub's with the published listing, as below. Its
modules enriched since the pull are not identifiable from here either; re-enriching against the lane after `cache
pull` is the safe move where the timing fits.

**`cache pull` checks a current label against the listing.** For a pulled cache (a pull record of this repo; never a
local build, which differs from the hub by design) whose label equals the hub's, `cache pull` and `cache prepare` list
the repo with detail and compare every kept file: its size, and, for a file of at most 256 MiB, the LFS sha256 the
listing states. A file that differs, or is absent, is fetched again, with the label withdrawn first and placed again
once the file is the release's. The outcome is `refreshed`, and the note names the files. A listing that cannot be
read leaves the cache as it is, outcome `unknown`. `enrich` reads no hub for a whole recorded cache and does not run
this check. Above 256 MiB only sizes are compared: hashing an AlphaGenome AVI shard on every pull would be minutes of
disk reads, and a release that moved changes a parquet's size in practice. A file stored in git rather than LFS
carries no digest in the listing and is compared by size.

No public name, field, flag or vocabulary moves. Tests: `test_download.py` (the reproduction on both paths, the
pre-RM420 record with an equal and with a differing label and on the `enrich` path, a build an `enrich` run passes
over, a build stating the hub's own label on either path, the label a fetch withdraws and the `cache pull` after it,
a pull's own label an `enrich` run withdrew, a build lacking a part on both paths, a `release.json` that could not
be fetched, a pull killed after placing its label, a resume of the same release on both paths and one across a
release boundary, each repair's second lap) and `test_cache_pull_follows_the_hub.py` (the knots, with and without a
`release.json`, Ensembl's manifest left in place when `release.json` could not be asked, STRchive's old label never
kept over a new catalogue, and the listing check: a size, a digest, the hashing bound, agreement, `enrich` and builds
untouched, an unreadable listing, a refetch cut short). Each arm of the fix reverted on purpose turns at least one
red, and RM420's tests pass unchanged.

## 2026-11-14 — `v0.8.7`: enricher 0.8.7 (a patch, cut from `main`)

Only the enricher changed source since `v0.8.6`, so it alone moves; format and compiler stay 0.8.6 and are not
rebuilt. The enricher's floors stay `just-dna-format>=0.8.6` and `just-dna-compiler>=0.8.6`, and no third-party floor
moved. Both items are text only: nothing adds a public name, field, table, flag or warning code, and no outcome,
return value or raise changes for a direct caller.

- **What it carries:** RM442 (the two AlphaGenome licence rows' `notice` and `license` say what the saved terms say:
  the Atlas row states the training bar of the Output Terms effective 2026-10-09 beside June 2025's, and the AVI row
  cites the Output Terms' restriction 2 instead of the Additional Terms' prohibition 4) and RM444
  (`grch37.recover_rsid`'s text says no more than it matched: a `none` beside overlapping records counts them and says
  to retry at a neighbouring anchor, and a position-only `recovered` makes its advice conditional).
- **Release record:** none, as for 0.8.1. The compiler did not change, so a recompile moves nothing; the release
  record axes measure compiled output only.
- **After upgrading:**
  1. Raise the enricher's floor to `>=0.8.7`; format and compiler stay `>=0.8.6`.
  2. A module whose AlphaGenome rows were enriched before this carries the old licence text in `sources.csv`.
     Re-enrich it to take the corrected text; its digest moves, which is the intended effect. No licence axis
     moves, and no gate reads `notice`.
  3. A caller that matched `recover_rsid`'s old sentences ("records nothing here" beside overlapping records, the
     `--ref`/`--alts` flag names) reads the new ones; the `outcome` field is the stable key.

## 2026-11-14 — RM444: `recover_rsid` says no more than it matched (patch, cut as `v0.8.7`)

`grch37.recover_rsid`'s result text over-claimed in four places, reported on CFTR F508del (S155), whose GRCh37
record is padded at Ensembl's own anchor, one base right of VCF's spelling. A `none` beside overlapping records
said "dbSNP records nothing here"; it now says no record starts here, counts the overlaps, and says to retry at a
neighbouring anchor before reading it as absence. "Records nothing here" stays for an empty answer. The note no
longer says "with the alleles given" when none were. A `recovered` with no `ref` says it matched on position
alone and makes its advice to author the rs-number conditional, since at a padded indel's VCF position the record
starting there is the anchor base's SNV. The `ambiguous` text names the arguments `ref`/`alts` instead of the CLI
flags. The docstring and ENRICHER.md say the anchor may be neither VCF's nor HGVS's. No outcome or field changes;
the tests replay Ensembl's real answers at the three F508del positions.

## 2026-11-14 — RM442: the two AlphaGenome licence rows say what the terms they quote say (patch, cut as `v0.8.7`)

Three sentences in `licensing.py` misstated the AlphaGenome terms, found when the liaison saved the live texts
(26db64cb). The Atlas row's `notice` gave only the June 2025 training bar; it now also states the bar in the Output
Terms effective 2026-10-09, which forbid training any model except an AlphaGenome-like one under the Model
Parameters Terms, for Output generated from that date. Its `license` dated the Output Terms with the Additional
Terms' 2026-09-08; it now names 2025-06-25 and 2026-10-09. The AVI row cited the Additional Terms' prohibition 4,
which exempts Permissive artifacts such as AVI; it now cites the Output Terms' restriction 2 (June 2025 text),
which binds a holder who has not agreed to the Additional Terms and has no such carve-out. No licence axis moves
and no gate reads `notice`. A module re-enriched after this carries the new text in `sources.csv`, so its digest
moves; that is the intended effect.

## 2026-11-13 — `v0.8.6`: format, compiler and enricher 0.8.6 (a patch, cut from `main`)

Format and the enricher move because each changed source since `v0.8.5`: format for RM439, the enricher for RM440.
The compiler's source did not change. It moves because its floor must name the format's current version
(`test_workspace_versions`), so its `pyproject.toml` changes, and a published 0.8.5 cannot take a second set of
metadata. The enricher's floors are `just-dna-format>=0.8.6` and `just-dna-compiler>=0.8.6`, the compiler's
`just-dna-format>=0.8.6`. No third-party floor moved. Nothing adds a public name, field, table, flag or warning code,
and no return value or raise changes for a direct caller: RM440 adds one log line.

- **What it carries:** RM439 (`VariantRow.stat_significance`'s description says the level is the module author's
  verdict across the variant's evidence, with no threshold of its own), RM440 (`enrich --rederive` logs one warning
  per run naming the rows that lost a back-filled rsID on RM438's no-host arm), and RM437's doc half
  (INTEGRATION_0_8 § 3 says the `ensembl` lane carries the core only, to keep the current source for consequence,
  clinical flags and frequencies until 0.9, and why a hand-fetched `groups/` sidecar is unsafe). RM437 itself, the
  route that pulls those sidecars, stays open for 0.9.
- **Release record** (`RELEASE_RECORDS["0.8.6"]`, measured from 0.8.5, the last published compiler): 22
  reference modules, nothing moved on any axis. RM439's description reaches one line of `describe variants.csv` and
  no compiled output. RM440 writes nothing to any table. No recompile is needed.
- **After upgrading:**
  1. Raise floors to `>=0.8.6`.
  2. Nothing else is required. RM440's warning appears on `enrich --rederive` only, and only where a recorded row
     loses its back-filled rsID; its phrase is "lost its back-filled rsID on this re-derivation".

## 2026-11-13 — RM440: a re-derivation that drops a back-filled rsID on RM438's no-host arm says so (patch, cut as `v0.8.6`)

Since RM438 (0.8.5), `enrich --rederive` writes a coordinate-only row with no rsID where every rsID at its position
is refuted by the row's alleles, which replaces a recorded row that carried one. That is right, and it was silent:
only a diff of the table showed which rows lost theirs. The run now logs one warning, aggregated over the rows:
"N row(s) lost its back-filled rsID on this re-derivation: no rsID at its position hosts an allele the row states",
with the first five variant keys. A log line, no warning code; nothing written to the table changes. The registry's
re-derivation of its three ClinVar panels is where it will be read. RM438's residual.

## 2026-11-13 — RM439: a variant's `stat_significance` says it is the module author's verdict across the evidence (patch, cut as `v0.8.6`)

`VariantRow.stat_significance` listed its four levels and said nothing more, while RM434 had just explained the
same word on `studies.csv`. The row-level description now says the level is the module author's verdict across the
variant's evidence, with no threshold of its own, and points at each study's own grade in `studies.csv` and its
`p_value_num` for a common scale. A description only: no digest, member or check moves. RM434's residual.

## 2026-11-12 — `v0.8.5`: format, compiler and enricher 0.8.5 (a patch, cut from `main`)

Format and the enricher move because each changed source since `v0.8.4`: format for RM434, the enricher for RM432,
RM436 and RM438. The compiler's source did not change. It moves because its floor must name the format's current
version (`test_workspace_versions`), so its `pyproject.toml` changes, and a published 0.8.4 cannot take a second
set of metadata. The enricher's floors are `just-dna-format>=0.8.5` and `just-dna-compiler>=0.8.5`, the
compiler's `just-dna-format>=0.8.5`. One third-party floor moved **down**: the enricher requires `tenacity>=9.0.0`
where 0.8.1 to 0.8.4 required `>=9.2.1` (RM436). Nothing adds a public name, field, table, flag or warning code.
Two behaviours change for a direct caller: two snapshot readers raise where they returned an empty value (RM432),
and `resolve_variants` may now withhold an rsID it used to attach (RM438).

- **What it carries:** RM432 (`gene_metrics.lookup_snapshot` and `civic_refutation.civic_snapshot_rows` raise
  `FileNotFoundError` on a reference they cannot read; the CIViC refutation skip's log line is reworded, and the
  citations and gene-metrics passes now say when they could not read a snapshot), RM434
  (`StudyRow.stat_significance`'s description says whose threshold a level is), RM436 (the enricher accepts tenacity
  9.0 again, so it resolves beside google-genai), and RM438 (a coordinate-only row's back-filled rsID is narrowed by
  the row's alleles on both paths, a corrected derivation of `resolution.csv`). Beside them, the GWAS pass's
  docstrings quote the Catalog v2's published budget of 15 queries a second (no behaviour moves), and RELEASE_CYCLE
  states that a moved floor moves its package.
- **Release record** (`RELEASE_RECORDS["0.8.5"]`, measured from 0.8.4, the last published compiler): 22
  reference modules, nothing moved on any axis. RM434's description reaches `describe studies.csv` and no compiled
  output. RM438's correction is to `resolution.csv`, an enricher output the record does not measure; its entry
  below declares it, with the registry's exposure measured on production (nothing published moves on either arm).
  No recompile is needed.
- **After upgrading:**
  1. Raise floors to `>=0.8.5`.
  2. A project that carried a `tenacity>=9.2.1` override to resolve the enricher beside google-genai can drop it.
  3. A direct caller of `gene_metrics.lookup_snapshot` or `civic_refutation.civic_snapshot_rows` catches
     `FileNotFoundError`, raised for a reference with no parquet behind it; `{}` and `[]` now mean only "read, and
     nothing matched".
  4. A direct caller of `resolve_variants` expects a coordinate-only row at a position several rsIDs share to come
     back with no rsID and an `rsid_ambiguous` warning naming every candidate, where it used to get the first in
     string order; and none, under `rsid_without_resolution_label`, where the row's alleles refute every rsID there.
  5. Re-derive (`just-dna-enricher enrich <spec-dir> --rederive`) any module whose coordinate-only rows were
     back-filled from a snapshot, to apply RM438's correction; a recorded row is otherwise kept as it is. The three
     ClinVar panels still on pre-0.8 tables are where it applies on the registry.

## 2026-11-12 — RM438: a coordinate-only row's back-filled rsID is narrowed by the row's alleles, on both paths (patch, cut as `v0.8.5`)

`resolve_variants` gave a coordinate-only row the first rsID at its `(chrom, start, ref)` in string order and never
read the genotype. dbSNP 157 added a 16 bp insertion (`rs2517910443`) at CYP2D6*4 (`22:42128945`, `rs3892097`), so an
`A/G` row there got the insertion, with no warning. The enrich path flagged its pick `ambiguous` but chose it the same
blind way. One private rule, `resolver._hosting_rsids`, now narrows a position's rsIDs on both paths. It reads the
row's `alts` when stated (with its `ref`), else every genotype the variant's rows author, and judges them with the
forward direction's hosting predicate (`site_verdicts`). An undecided verdict keeps a candidate. An allele it cannot
read (`*`, symbolic, unparseable, no genotype) narrows nothing. On the enrich path a row stating one ALT was already
allele-exact and is unchanged; `resolve_variants` never read `alts` before, so there it now matches the ALT too. A key
whose rows name different rsIDs (`A/C` and `C/<insertion>` at one coordinate) gets none, since each label is refuted
by a row. No public name and no warning code is added.

- **`resolve_variants` (deprecated, removed at 1.0; called directly by consumers).** One rsID left is attached. More
  than one is **withheld** with `rsid_ambiguous` naming every one, since this path writes nothing that could mark a
  pick. None left, where rsIDs sit at the position, attaches nothing and says, under `rsid_without_resolution_label`,
  that none there can host the row. **A behaviour change for a direct caller:** a row that got an rsID may now get
  none and a warning, and the ref-less multi-allelic pick with its "Specify ref to disambiguate." warning is gone.
- **`enrich` writes a corrected derivation of `resolution.csv` (P3).** It keeps pick-and-flag, applied to what is
  left: an `ambiguous` row becomes `resolved` where exactly one rsID hosts the genotype, and keeps `ambiguous` with a
  shorter `rsid_alternates` where several do. Where none hosts, the row is written with no rsID (`source=authored`),
  as an allele-exact miss already was. That reaches rows that were `ambiguous`, **and rows that were `resolved` on a
  single back-filled rsID the genotype refutes**. A link whose candidates the row refutes is a miss, so ClinVar is
  read next, and a row's `source` can move from `cache` to `clinvar`. Rows move only when a table is next written
  (a fresh `enrich`, or `--rederive`). Merge-not-clobber keeps a recorded row otherwise.
- **Exposure, measured.** The registry ran the exposure query on production, read-only, over the latest version of
  all 24 published modules: 439,752 `resolution.csv` rows, 0 with `status=ambiguous`, 0 with `rsid_alternates`. So
  no published `ambiguous` row moves. The query, kept for the re-derivation ahead: `status=ambiguous`, a coordinate
  `variant_key`, and `alts` empty or multi-valued. The registry then ran the second query on production, read-only:
  `status=resolved`, `source` `cache` or `clinvar`, a coordinate `variant_key` with `rsid` set, and `alts` empty or
  multi-valued. 7 rows carry a snapshot back-fill (`source=cache`), all in one module (smell 0.1.1), and each row's
  authored genotypes sit within its own `ref`/`alts`, so none is refuted. **Nothing published moves on either
  arm.** 51,249 more rows carry a ClinVar back-fill, all in the three ClinVar panels still on pre-0.8 tables
  (cancer, cardio, pathogenic 2.0.0); their re-derivation on 0.8.5 is where this change applies. The test registry
  was not measured.

From S151 and S152.

## 2026-11-12 — RM436: the enricher accepts tenacity 9.0 again, so it resolves beside google-genai (patch, cut as `v0.8.5`)

RM371 floored `tenacity>=9.2.1` so every retried client could spell `wait_exponential_jitter(multiplier=…)`, the
keyword 9.2.1 renamed from `initial`. Every google-genai release caps `tenacity<9.2.0`, so a consumer depending on
both (just-dna-lite) could not resolve the 0.8 trio without an override, and a relock that did not raise the
enricher's own floor kept a mixed trio silently. The floor is now `tenacity>=9.0.0`. One private helper in `net.py`
builds every backoff and picks `multiplier=` or `initial=` by the installed constructor's signature, so RM371's
deprecation warning stays silent on 9.2.1 and newer, and 9.0 and 9.1 get the keyword they take. A test holds that no
client calls `wait_exponential_jitter` itself, and the floor is the release a run proved: the enricher suite passed
on tenacity 9.0.0 and on the locked 9.2.1. Backoff timing is unchanged. No public name moves. From S149.

## 2026-11-12 — RM434: a study's `stat_significance` says whose threshold it is (patch, cut as `v0.8.5`)

`StudyRow.stat_significance` listed its four levels and stated no threshold behind any of them, so a reporter graded
a look-up replication at P 0.002 against the genome-wide scale and wrote `not_significant`, beside a failed look-up
at P 0.6. The description now says the level is the authors' verdict at the threshold of the study's own test, that
a pre-specified look-up which passes is `significant`, and that `p_value_num` is the column to threshold on one
common scale. A description only: no member, digest or check moves. A fifth member (`nominal`) was declined, since
`p_value_num` already lets a reader compute it. From S147.

## 2026-11-11 — RM432: two snapshot readers raise on a reference they cannot read, instead of answering "nothing found" (patch, cut as `v0.8.5`)

`gene_metrics.lookup_snapshot` returned `{}` and `civic_refutation.civic_snapshot_rows` returned `[]` for a
reference with no parquet behind it, the value of a lookup that read the snapshot and matched nothing. Both now
raise the built-in `FileNotFoundError`, naming the path; `{}` and `[]` keep meaning "read, and nothing matched".
**A behaviour change for a direct caller** of either function, which must now catch it. The three callers in the
enricher report could-not-read: the gene-metrics pass treats the snapshot as not consulted (offline, it no longer
writes a `not_found` row naming a release it never opened, and names the genes as never asked), the CIViC
refutation check is skipped with a warning naming the path, and the citations pass warns that it mapped variants
from the curated name identities alone (a mistyped `--civic-snapshot` used to fall back silently). No new public
name or warning code. From S146.

## 2026-11-11 — `v0.8.4`: format, compiler and enricher 0.8.4 (a patch, cut from `main`)

Format and the enricher move because each changed source since `v0.8.3`: format for RM425, the enricher for RM426,
RM427 and RM428. The compiler's source did not change. It moves because its floor must name the format's current
version (`test_workspace_versions`), so its `pyproject.toml` changes, and a published 0.8.3 cannot take a second
set of metadata. The enricher's floors are `just-dna-format>=0.8.4` and `just-dna-compiler>=0.8.4`, the
compiler's `just-dna-format>=0.8.4`. One public attribute is new, `GwasCatalogClient.size_refusals` (RM428's
count of refused first pages; a patch should not have added it, and RM429 puts it on the result in the next minor).
Nothing else adds a public name, field, table, flag or warning code.

- **What it carries:** RM425 (`effect_size`'s description names the single strongest track), RM426
  (`GeneLocusConflict` names both readings of a gene paired with a variant on another chromosome), RM427 (the
  ClinVar-pass skip names `cache pull --only clinvar` and `clinvar build`, commands that exist), and RM428's asks
  1 to 3 (the GWAS pass asks for a page of 500, and asks a refused first page once more with no size). RM428's
  ask 4, a `v0.7.4` for the 0.7 line, was declined by the maintainer, so RM428 closes here. Beside them, two
  changes no installed package carries: a test fix that keeps huggingface-hub 2.4's agent-registry fetch inside
  the network fence, and the weekly dependency bump of the lock (huggingface-hub 2.4.0 among it; no published
  requirement moved).
- **Release record** (`RELEASE_RECORDS["0.8.4"]`, measured from 0.8.3, the last published compiler): 22
  reference modules, nothing moved on any axis. No recompile is needed.
- **After upgrading:**
  1. Raise floors to `>=0.8.4`.
  2. Re-run `just-dna-enricher gwas <spec-dir>` on any module whose GWAS pass ran on enricher 0.8.0 to 0.8.3
     after the GWAS Catalog's change (some time after 2026-11-04). Those runs asked for a page the Catalog now
     refuses, so they filled no `gwas_effects.csv` row and reported every rsID as could-not-ask; nothing was
     written in their place, so the re-run fills the table. Enricher 0.7.3 fails for another reason (its v1 API
     answers 410), and no 0.7.4 will be cut: upgrading to 0.8.4 is the only fix.

## 2026-11-11 — RM428: the GWAS pass asks for a page the Catalog accepts, and survives the next drop (patch, cut as `v0.8.4`)

The GWAS Catalog's REST API v2 began refusing any page above 500 associations with a bare 400 some time after
2026-11-04, and the pass asked for 1000, so its first request failed for every rsID and it filled no
`gwas_effects.csv` row on any module (reported as could-not-ask, never as empty). It now asks for 500 and still
follows `_links.next`, so a variant with more associations comes back whole. A 400 to an rsID's first request is
asked once more with no `size`, at the Catalog's own default page; the run warns once naming the refused size, and
the extra request is counted in `requests_made`. A second 400, or one on a later page, stays could-not-ask. An
opt-in live test (`JUST_DNA_NETWORK_TESTS=1`) asks with the page size the pass uses and expects a 200. No public
name, field or check result moves. Every installed 0.8 enricher fails this way until it upgrades. 0.7.3 fails for
another reason (its v1 API answers 410) and stays broken: the maintainer declined a `v0.7.4` (desk #252), so
upgrading to 0.8.4 is the only fix. From S143.

## 2026-11-10 — RM427: the ClinVar-pass skip names commands that exist (patch, cut as `v0.8.4`)

With no ClinVar snapshot reachable, the clinical-assertion pass told the reader to run `clinvar pull`, in its log
line and in the `assertions` command's own line. No app registers that command; the fetch is `cache pull`. Both
lines now read "provision one with `cache pull --only clinvar`, or build one with `clinvar build`" (the log line
with the `just-dna-enricher` prefix). A new test resolves every command quoted in the three packages' sources
against the two apps' command trees, so a quote left behind by a moved command fails the suite. Wording and a test
only: no public name, field or check result moves. From S142.

## 2026-11-09 — RM426: the gene-versus-chromosome finding stops guessing which half is wrong (patch, cut as `v0.8.4`)

`check-identifiers`' `GeneLocusConflict` closed on "a real symbol beside an invented rsID is what a machine-written
summary produces". The check cannot see which half of the pairing is false, and S141's was a real rsID (rs1801394,
in MTRR) beside the wrong gene. The closing sentence now reads "Either half may be the wrong one: a real symbol
beside an invented variant, or a real variant paired with the wrong gene, and a machine-written summary produces
both. Look up which gene <variant> sits in, then check the row against the source you took it from." The first
sentence, the fact a reader greps, is unchanged byte for byte. No check result moves. From S141.

## 2026-11-09 — RM425: `effect_size`'s description says it is the single strongest track, not an aggregate (patch, cut as `v0.8.4`)

`ExpressionEffectRow.effect_size`'s description read "aggregated over the scorer's tissue tracks". The enricher writes the
single strongest track with its sign kept, so a size whose sign contradicts `effect_direction` (the majority sign) is
correct, and the description now says so; ranking by `|effect_size|` ranks each variant's most extreme single tissue.
Wording only: no field, type or artifact byte moves. Reaches `describe` and the authoring reference. From S140.

## 2026-11-09 — `v0.8.3`: format, compiler and enricher 0.8.3 (a patch, cut from `main`)

All three packages move, because each changed source since `v0.8.2`: format for RM423, the compiler for
RM422, the enricher for RM423's other half and the rest. The enricher's floors are `just-dna-format>=0.8.3` and
`just-dna-compiler>=0.8.3`, the compiler's `just-dna-format>=0.8.3`. Nothing adds a public name, field, table,
flag or warning code; RM422 is one more arm of the existing `derived_row_orphan`, and RM423 corrects what
`merge_records` returns over moved bytes, declared in `INTEGRATION_0_8.md` § 4.

- **What it carries:** RM418 (one NCBI pacing gate per process), RM420 (`cache pull` and `cache prepare` follow
  the hub's release over a pulled cache), RM409 (Ctrl-C stops the Open Targets mirror and the AlphaGenome build
  within a chunk), RM421 (a 120 s default timeout on every bulk download, so the stall RM409's entry leaves
  open now raises and is retried), RM422 (a `resolution.csv` row no authored table names is reported), RM423
  (a later command no longer re-signs records of checks it did not run over moved bytes).
- **Release record** (`RELEASE_RECORDS["0.8.3"]`, measured from 0.8.2, the last published compiler): 22
  reference modules, nothing moved on any axis. No recompile is needed.
- **After upgrading:**
  1. Raise floors to `>=0.8.3`.
  2. `cache pull` or `cache prepare` once: a lane pulled earlier moves to the hub's current release (gnomAD
     constraint to `gnomad_v4.1.2_constraint`, STRchive to `strchive_v2.28.0`). A STRchive catalogue pulled
     before this release carries no pull record and is left alone; move it aside and pull.
  3. A `verification.json` written by 0.8.2 or earlier over authored bytes edited since may hold records its
     last writer carried across the edit; the fix does not repair it. Re-run the checks it names, or delete it
     and re-run every pass that writes it.
  4. Delete any `resolution.csv` rows a new `derived_row_orphan` warning names: `enrich` never removes them.

## 2026-11-09 — RM423: a later command no longer re-signs the records of checks it did not run over rows they never read (patch, cut as `v0.8.3`)

- **`merge_records` drops the earlier records once the authored bytes have moved** (RM423, from S139).
  With `existing_still_binds=False` the result is this run's records alone, newest-wins among them. Before, a
  record for a check the run did not put was kept whatever the bytes did, and `record_verification` signed it
  under the binding of the module as it now stands. So after an author edited a table, any later command that
  wrote `verification.json` (`enrich`, `literature`, a `check-*`) published the old answer as this module's: a
  finding on a row the author had removed, or a `findings=0` pass over rows the check never read. The compiler
  then saw a bound document and kept the block.
- **The run names what it drops.** `record_verification` logs one warning listing each check whose record it
  dropped because the bytes moved; re-run those checks to record them again.
- **Unchanged while the bytes stand still:** the default stays `True`, and a check a run did not put keeps its
  earlier record (RM45), as does an answer a fresh skip would otherwise replace (RM72). The closure was already
  dropped on moved bytes (RM73). No public name moves. A corrected derivation of a public function's output, so
  declared rather than silent: see [INTEGRATION_0_8 § 4](history/INTEGRATION_0_8.md#4-known-issues) for documents
  written by 0.8.2 or earlier.

## 2026-11-09 — RM422: a `resolution.csv` row for a variant the module no longer names is reported (patch, cut as `v0.8.3`)

- **`validate` and `compile` name a resolution row no authored table asks about** (RM422, from S138). A module
  that dropped a variant after `enrich` kept that variant's `resolution.csv` row, and every check over the table
  asked only about rows an authored table names, so `--strict` said nothing and the compile hashed the file into
  `manifest.derived`. Now one more arm of `derived_row_orphan` reads: "resolution.csv places {n} identity(ies) no
  table in this module names: {orphans}. Delete those rows: `enrich` keeps a row it is not asked about, so no run
  removes them."
- **A row is the module's own** when its `variant_key` or `rsid` is named by `variants.csv` or any locus table
  (`haplotypes.csv`, `pharm_variants.csv`, `heteroplasmy.csv`), or is a study's `proxy_rsid`: the subjects `enrich`
  asks about. No reference example gains the warning.
- **Unchanged:** a warning in both modes, never a refusal (a hand-kept row is plausible mid-edit), and no new code
  or public name. The row never reached a parquet, so `artifact.digest` and `content_signature` do not move.

## 2026-11-08 — RM421: a bulk download from a server that goes silent is given up on, not waited on forever (patch, cut as `v0.8.3`)

- **Every bulk download now has a timeout** (RM421). `net.stream_to_file` defaults to 120 s when its caller
  names none; before, the default was no timeout at all, and eleven of the fourteen builder downloads named none
  (`clinvar` twice, `constraint`, `drug_labels`, `mitomap`, `strchive`, `clinpgx`, `pubmind`, and the Open Targets
  listing and parts). A server that accepted the connection and then sent nothing blocked the build forever, with
  no retry line and, on the Open Targets pool, no Ctrl-C. Now the stall raises a read timeout, which is retried as
  a transport error and then reported as the lane's own error, so a `cache rebuild` moves on to the next lane.
- **A slow mirror is not cut off:** the timeout bounds the gap between two chunks, not the whole download.
- **Unchanged:** no public name moves, and this is not a setting. A caller's own `timeout=` still wins, including
  an explicit `None`, which no caller in the package passes; `civic`, `clinvar_gkm` and `mane` no longer name the
  120 s they passed, since it is the default now.

## 2026-11-08 — RM409: Ctrl-C stops the Open Targets mirror and the AlphaGenome build mid-download (patch, cut as `v0.8.3`)

- **An interrupt stops the in-flight work within a chunk** (RM409). `opentargets build` and
  `cache rebuild --only opentargets` used to wait, after Ctrl-C, for every part already downloading to stream to
  its end, so an interrupt about 1 GB into the ~22 GB mirror was ignored twice and needed SIGTERM. The workers now
  stop at their next chunk, and a part cut short is removed rather than left under its name; the parts that
  finished stay, and the next run resumes past them. A failed part stops the others the same way, so the failure is
  reported when it happens.
- **The AlphaGenome AVI build had the same shape over whole contigs** and stops at the next block now, with no
  contig written and no `tabix` left running.
- **Unchanged:** no public name moves. A part whose connection stalls without sending anything still stops only
  when its next chunk arrives, since bulk downloads carry no read timeout.

## 2026-11-08 — RM420: `cache pull` and `cache prepare` bring a newer published release (patch, cut as `v0.8.3`)

- **A pulled lane follows the hub's release** (RM420). `cache pull` and `cache prepare` compare the release label a
  cache holds with the one its repo publishes, read by the lane's own label reader, and re-pull a cache that came
  from a pull of that repo when the two differ, keeping a file only where the new manifest attests it. On 0.8.2 a
  machine that already held a lane stayed on it: gnomAD constraint at `gnomad_v4.1_constraint` though
  `gnomad_v4.1.2_constraint` is published, STRchive at `strchive_v2.26.0` against `strchive_v2.28.0`.
- **A lane built on this machine is left alone** and printed with both labels, since it may not be uploaded yet. A
  builder writes no pull record, and the record now states the `release.json` its pull placed, so a build over an old
  pull is not taken for one. `cache pull` also stops writing a record over an unrecorded build and replacing its
  `release.json` with the hub's.
- **Unchanged:** `enrich` never reads the hub for a whole cache, and a hub that cannot be read serves the cache as it
  is, with a warning. No public name moves.
- **Still needed once:** a STRchive catalogue pulled before this patch carries no pull record, so it is left alone;
  move it aside and pull. On 0.8.2 itself the workaround in INTEGRATION_0_8 § 4 stays.

## 2026-11-08 — RM418: two NCBI clients in one process share one pacing gate (patch, cut as `v0.8.3`)

- **An `EutilsClient` built without a gate takes the process's NCBI gate** (RM418), one per interval, so the rsID
  check and the literature pass, or two enrichments a host runs on two threads, pace against NCBI's one budget per
  key or address instead of each to the full rate. A gate handed in is still used as handed, and no public name
  moves. A shared gate's `spent` now counts every default-built client's attempts against NCBI.
- **Not in it:** separate processes still pace apart (RM404, 0.9), and the other services' clients still build a
  gate each, the two Ensembl REST clients first (RM419).

## 2026-11-07 — `v0.8.2`: format, compiler and enricher 0.8.2 (a patch, cut from `main`)

All three packages move, because each changed source since `v0.8.1`: format and compiler for RM414 and
RM415, the enricher for the rest. The enricher's floors are `just-dna-format>=0.8.2` and
`just-dna-compiler>=0.8.2`, the compiler's `just-dna-format>=0.8.2`. Nothing adds a public name, field, table,
flag or warning code; the new names are private in the 0.8 line (RM412 makes them public in 0.9).

- **What it carries:** RM408 (the Open Targets snapshot has a repository and a pull route), RM410 (gnomAD
  constraint 4.1.2), RM411 (`cache rebuild --dry-run` takes nothing), RM413 (the cache-lane prerelease gates),
  RM414 and RM415 (two repeat-bin warnings reworded), RM416 (`--pin` taken or refused), RM417 (gnomAD API
  constraint rows stop claiming v2.1.1).
- **Release record** (`RELEASE_RECORDS["0.8.2"]`, measured from 0.8.0, the last published compiler): 22
  reference modules, nothing moved but warnings in 2 (RM414's text). No recompile is needed.
- **After upgrading:**
  1. Raise floors to `>=0.8.2`.
  2. `cache pull --only opentargets` fetches Open Targets instead of building it (~5.5 GB against ~22 GB).
  3. Rows labelled `gnomad_v2.1.1_constraint` in a module's `gene_metrics.csv` hold v4.x numbers (RM417,
     declared in `INTEGRATION_0_8.md` § 4); delete the file and enrich again to relabel them.
  4. The constraint snapshot moves to 4.1.2 once it is published after this release; existing 4.1 rows are
     kept on a re-run.
  5. A `--pin` for a lane that cannot take one now stops the run; drop it.
  6. `cache rebuild --dry-run` no longer builds: build without `--publish`, then dry-run to rehearse the upload.

## 2026-11-07 — RM414 and RM415: two repeat-bin warnings stop misstating a module (patch, cut as `v0.8.2`)

- **The repeat- and copy-number warnings name the field the module reads** (RM414, S136). When every bin
  declares a `source_field` and none is VCF 4.4's own (`RUC`, `CN`), `measure_field_fractional` and
  `measurement_spans_bins` name it (`FORMAT/REPCN`) and speak conditionally, instead of telling the author
  their field is a Float and sending them to `CIRUC`. Codes, firing conditions and the published fragments
  are unchanged; `reference_examples/htt_repeat_expansion` is one such module.
- **`bins_ungrounded` no longer says "no bin pmid" when a bin carries one** (RM415, S137): with one bin
  cited, the clause reads "carry no grounding evidence of their own (…; N other bin(s) do cite one)".

## 2026-11-07 — RM417: gnomAD API constraint rows stop claiming v2.1.1 (patch, cut as `v0.8.2`; a corrected label)

- **Gene-metrics rows taken from the live gnomAD API are labelled `gnomad_api_constraint`** (RM417), not
  `gnomad_v2.1.1_constraint`. The API serves gnomAD 4.1.1 or later: its answer for chrX's DMD, a gene no release
  before 4.1.1 has constraint for, is 4.1.2's to every digit. The answer names no release, so the label names
  the route.
- **Declared, per the charter's staleness clause:** a row already labelled `gnomad_v2.1.1_constraint`, in any
  module enriched since 0.5.0, holds whatever the API served on its `fetched_at` date, a v4.x number and never
  v2.1.1. Nothing rewrites it: a re-run counts it as done and adds nothing beside it. To relabel a module,
  delete its `gene_metrics.csv` and enrich again, which moves its fact hash. `INTEGRATION_0_8.md` § 4 carries
  it as a known issue.

## 2026-11-07 — RM410, RM416: gnomAD constraint 4.1.2, and `--pin` taken or refused (patch, cut as `v0.8.2`)

- **The constraint snapshot is gnomAD 4.1.2** (RM410), was 4.1: 19,511 genes where 4.1 had 18,111, chrX and
  chrY for the first time, and gnomAD's recomputed pLI, LOEUF, o/e and z-scores (LOEUF moved for 17,214 of
  4.1's genes). The builder reads the release's `.tsv.bgz` and labels the snapshot from the file's own name,
  `gnomad_v4.1.2_constraint`; it was the constant `gnomad_v4.1_constraint`.
- **After upgrading:** a module's `gene_metrics.csv` rows from the 4.1 snapshot keep their label and values on
  a re-run (a row from any release of the snapshot counts as done); to move a module to 4.1.2, delete the file
  and enrich again, which moves its fact hash. `cache pull --only constraint` brings the new snapshot once it is
  published.
- **`cache rebuild --pin` is taken or refused** (RM416). Nine lanes ignored it and built their default, so
  `--pin constraint=4.1.2` built 4.1 without a word. Seven lanes take one (`acmg`, `civic`, `clinvar_gkm`,
  `constraint`, `mane`, `opentargets`, `strchive`); a pin for another lane is refused before the run, by
  `cache rebuild` and `cache prepare`.
- **Known, not fixed here:** gene-metrics rows taken from the live gnomAD API are labelled
  `gnomad_v2.1.1_constraint`, and the API serves 4.1.1 or later (RM417, open).

## 2026-11-07 — RM413: no cut while a lane with a repository has nothing published in it (patch, cut as `v0.8.2`)

- **Every cut now passes three cache-lane gates** (RM413, `enricher/tests/test_prerelease_gates.py`): stage
  parity (a published lane can be pulled, every publish command has a `--dry-run`, and a lane built here and
  published nowhere names what bars it, so "no repository yet" fails), idempotency (`cache status`,
  `cache rebuild --dry-run` and every `publish --dry-run` write nothing and answer the same twice), and,
  under `JUST_DNA_NETWORK_TESTS=1`, a published release in every lane's repository. 0.8.0 passed none of the
  three for Open Targets. Tests and the release rule only; nothing a consumer imports moves.

## 2026-11-07 — RM411: `cache rebuild --dry-run` takes nothing (patch, cut as `v0.8.2`)

- **`cache rebuild --dry-run` no longer downloads or builds** (RM411, a bug: a dry run that writes is not
  one). It ran the whole rebuild and skipped only the upload, so rehearsing `--only opentargets --publish`
  began a 22 GB download into `<out>/opentargets/source/`. It now prints, per lane, what a run would build,
  from where and into which directory, the release this machine holds and, with `--publish`, the release
  the lane's repo states (*nothing published* and *could not ask* kept apart). A snapshot already in
  `<out>/<lane>` has its upload rehearsed.
- **After upgrading:** a script that used `--publish --dry-run` to build and then rehearse now gets the plan
  only. Build with `cache rebuild` (no `--publish`), then run `--publish --dry-run` to rehearse that build.
  No public name, flag or warning code; 0.9 adds an opt-in download rehearsal (RM412).

## 2026-11-07 — RM408: the Open Targets snapshot has a repository and a pull route (patch, cut as `v0.8.2`)

- **`cache rebuild --only opentargets --publish` publishes the Open Targets snapshot to
  `just-dna-seq/opentargets`, and `cache pull --only opentargets` pulls it** (RM408). The lane shipped in 0.8.0
  with a builder and no repository, so every deployment had to download ~22 GB of Platform parquet to cut
  a ~5.5 GB snapshot, and a registry asking for the lane was told it was unpublished. The release is CC0-marked,
  and no decision had kept it unpublished: the code named the missing repository as the only gap.
- **After upgrading:** `cache pull` with no `--only` now fetches this lane too (~5.5 GB) once the repository
  holds a snapshot; until then it reports *not published yet*, as it does for `clinvar_gkm`, and
  `cache prepare` no longer builds the lane when it is absent (a pullable lane pulls). Build it locally with
  `opentargets build` meanwhile. A cache you already built is left as it is. No public name, field or
  warning code: the pull route is private in the 0.8 line.

## 2026-11-07 — `v0.8.1`: enricher 0.8.1 (a patch, cut from `main`; format and compiler stay 0.8.0)

**Only `just-dna-enricher` moves.** Neither `just-dna-format` nor `just-dna-compiler` changed a line of
source since `v0.8.0`, so both keep 0.8.0, are not built, and the enricher's floors stay `>=0.8.0`. Their
`uv-build<0.13` bound (below) therefore ships with their next release, not this one. Nothing adds a
field, table, parameter, public function or warning code: RM401's and RM403's new names are private in the
0.8 patch line, and 0.9 makes the batch knobs settings with RM404. Recut the same day, before the publish,
to take RM398 and RM407; nothing was published under 0.8.1 before them. The compiler is unchanged, so there is
no release record: a sweep would compare 0.8.0 with itself, and a compiled module needs no recompile.

- **RM398** — the third placement witness is dbSNP's own record, read from the merge check's `esummary`,
  where it was a live Ensembl REST request: independent of the snapshot, and no new request.
- **RM407** — an indel's VRS mint reads the reference once per locus, not once per `normalize` step.
- **RM401** — the live Ensembl link and the REST placement witness (until RM398) ask 20 rsIDs per request.
- **RM400** — a corrected derivation: live REST no longer writes loci on GRCh38 patch and alt contigs,
  and a re-derivation leaves recorded ones out instead of reporting `lost_allele`.
- **RM403** — every retry writes a WARNING line, and every give-up names its attempts and seconds.
- **RM397** — the wheel no longer ships the Atlas `.proto` sources a second time.
- **Tests and tooling** — the cross-tier floor check reads `just_dna_compiler.compiler` as a package
  (it read every import of it as absent from 0.8.0), and `scripts/build-dists.sh`.

**After upgrading**: `just-dna-enricher enrich <spec> --rederive` online rewrites a `resolution.csv` that
live REST filled with patch or alt-contig loci (INTEGRATION_0_8 § 4 names the case); new `resolution.csv`
rows name `dbsnp` where they named `ensembl` as `placement_witness`, and `sources.csv` gains a `dbsnp` row. No HuggingFace
snapshot changed.

## 2026-11-07 — RM398: the third placement witness is dbSNP's own record, not a live REST request (patch, cut as `v0.8.1`)

- **The placement witness reads dbSNP's GRCh38 placement from the `esummary db=snp` record the rsID merge
  check already fetches** (RM398, S132), for the same subjects live Ensembl REST was asked about: snapshot
  indels neither ClinVar witness holds. S117's misanchored ABO insertion is still withheld. The merge check is
  served the same records, so an online run asks dbSNP nothing new and REST nothing as a witness. New rows
  name `dbsnp` as `placement_witness` where they named `ensembl`, and `sources.csv` gains a `dbsnp` row at the
  `resolution` layer (public domain, release withheld). A run with the merge check off counts those indels as
  not asked. No public name, field or warning code.

## 2026-11-07 — RM407: an indel's VRS mint reads the reference once per locus (patch, cut as `v0.8.1`)

- **Minting an indel's VRS id reads one seqrepo window per locus** instead of one HTTP read per step of
  vrs-python's `normalize` (RM407): 1,024 bases each side, read once and served from memory; a slice past it is
  read as before, so no id changes. The registry's replay made 2,472 such reads, about ten per indel. The run's
  minter also keeps its ids, so the placement comparison and the minting pass normalize an allele once. No
  public name, field or warning code.

## 2026-11-07 — RM401: live Ensembl asks many rsIDs per request (patch, cut as `v0.8.1`)

- **The live Ensembl link and the REST placement witness ask 20 rsIDs per `POST /variation/:species`**
  instead of one GET each (RM401, S133). Each rsID gets the answer its GET would give: an rsID the batch
  leaves out is asked by GET, a merged one is found by its `synonyms`, and a failed batch is could-not-ask
  for every rsID in it, never `not_found`. No public name is added: the batch size (20) and the POST's
  read timeout (120 s) are fixed private constants in the 0.8 patch line, and 0.9 makes them settings with
  RM404. Only `EnsemblResolver` batches; an injected resolver is asked one rsID at a time, as before.

## 2026-11-07 — RM400: live REST no longer writes loci on GRCh38 patch and alt contigs, and a re-derivation leaves recorded ones out (patch, cut as `v0.8.1`)

- **Live Ensembl REST drops a mapping off the GRCh38 primary assembly** (`HSCHR17_1_CTG5`, `HG76_PATCH`)
  instead of writing it as a locus (RM400, S132), as the snapshot and the tier's other readers already do.
  An rsID REST maps only there is written `not_found`, as the snapshot answers it.
- **`enrich --rederive` leaves a recorded off-primary locus out of the comparison** and logs one warning
  counting them. A table REST filled on 0.7 or 0.8.0 no longer reads such a subject as `lost_allele`; the
  committed table drops the patch rows. No drift arm, carry reason, result field or warning code is added.

## 2026-11-07 — RM403: every retry writes a line, and every give-up says how many attempts and how long (patch, cut as `v0.8.1`)

- **An enricher request that is retried now says so**, at WARNING on the `just_dna_enricher.net` logger:
  `EnsemblResolver._rest_rsid(rs1801133): attempt 1 of 3 failed (ReadTimeout: …); retrying in 0.6 s`, and on
  giving up `…: gave up after 3 attempt(s) over 46.2 s (ReadTimeout: …)` (RM403, S133). Every client's policy
  carries it. Until now a timed-out attempt wrote nothing. No exception, return value or warning code moves:
  the give-up raises what it raised before. A host that filters the enricher's warnings will see more of them
  during an outage, one per retried attempt.

## 2026-11-05 — the enricher wheel shipped its Atlas build input beside the generated tree (patch, cut as `v0.8.1`)

- **The enricher wheel no longer carries `_atlas_protos/`** (RM397), the fetched AlphaGenome `.proto`
  sources the build generates the bindings from. Everything the runtime reads is under `generated/`, as
  before; the sdist still carries the sources, so a build from it needs no network. 0.8.0's wheel shipped
  five files a second time (about 50 KB). Nothing a consumer imports moves.
- **`scripts/build-dists.sh`** builds every workspace package into a fresh `dist/` and exits 3 when a
  wheel's non-`.py` files pass 3% of its bytes or a wheel holds the same bytes under two names.
- `just-dna-format` and `just-dna-compiler` bound `uv-build<0.13` in `[build-system]`.

## 2026-11-05 — 0.8.0: the cut

**Cut as 0.8.0 on 2026-11-05**, all three packages at one number: `just-dna-format`, `just-dna-compiler`
and `just-dna-enricher` each changed since `v0.7.3` and each takes `0.8.0` (PyPI's latest at the cut:
format 0.7.1, compiler 0.7.2, enricher 0.7.3). Every intra-workspace floor is `>=0.8.0`; `polars>=1.42.0`
stays, because just-dna-lite stays on polars 1.x. Publishing is the maintainer's, and the tag `v0.8.0`
follows the publish. Every entry below headed *(0.8, uncut)* ships in it. The surface delta and the
per-consumer lists are [INTEGRATION_0_8.md](history/INTEGRATION_0_8.md).

- **Consumer pre-integration was SKIPPED**, by the maintainer's call: an intentional, expedited shipment
  (RELEASE_CYCLE.md § Minors step 6 lets only the maintainer skip it). The consumers integrate against the
  published 0.8.0, from INTEGRATION_0_8.
- **The charter wording was vetted.** The changed sentences of Principle 4, Principle 7, the Goals bullet
  on the reference-snapshot layout and the Goals toolchain clause (*and the recorded toolchain*) were read
  old → new by the maintainer in chat on 2026-11-04 and accepted ("Good, I accept"). Each 2026-11-04 entry
  of [CONSTITUTION_AMENDMENTS_HISTORY.md](CONSTITUTION_AMENDMENTS_HISTORY.md) records it.
- **The release record, `RELEASE_RECORDS["0.8.0"]`, measured by two sweeps.** The release sweep (published
  compiler 0.7.2 under polars 1.44.2 against 0.8.0 under the locked polars 2.1.0, one spec root) measured
  6 of the 22 reference examples: `content_signature` moved on 1 (`hla_alleles`, whose `meta.csv` 0.7.2
  skips as unknown), every other axis on all 6. The other 16 are `unmeasured`: each commits a
  `resolution.csv` written by 0.8, which 0.7.2 refuses. With polars held at 1.44.2 the same six move the
  same way, so every byte move in the interval is the compiler's. The fixed-compiler sweep (0.8.0 under
  polars 1.44.2 and 2.1.0) moved `parquet_bytes` on 22 of 22 and nothing else. Because it explains no
  measured module on its own, the gate refuses a `toolchain` declaration, and none is made; the record's
  `evidence` states the move. **`toolchain_differs` is the normal case between 0.8 and just-dna-lite**
  (polars 1.x against 2.x): one compiler, two digests, one `content_signature`. Declared: RM363's contig
  spelling and RM361's `:None` key as corrections; the manifest additions of RM300, RM304, RM256, RM28,
  RM324, RM331, RM333 and RM292; the parquet columns of RM270, RM331, RM364, RM380, RM387 and RM325–RM336;
  RM380's DuckDB-path parity, which holds for facts and not bytes. The example data that moved (the
  split-snapshot regeneration, `pathogenic_clinvar`'s duplicate row, `cpic_gene_pairs`' NUDT15 anchor) is in
  the record's `evidence`, not declared, since no reach grammar confines a declaration to the examples.
  `sweep --toolchain-before … --release 0.8.0`: *release record for 0.8.0 covers the measurement*. RM342's
  tests pass under polars 1.44.2 and 2.1.0, and a manifest polars 1.44.2 wrote reads under both.
- **Known issues** ([INTEGRATION_0_8 § 4](history/INTEGRATION_0_8.md#4-known-issues)): RM385 (offline enrich
  cannot left-align an indel, for 0.9), RM376 (an offline and an online fill of one snapshot can differ),
  RM388 (placement readers that bypass `usable_loci`, parked), RM390 (the enricher does not say what
  compile will refuse, parked) and RM386 (publish pinning with no live run yet).
- **The release-gate sweep** added `literature.quotes_checked` (RM256) to INTEGRATION_0_8 § 1.2 and a
  § 1.44 of the new public names the reference docs document, and filed every closed item of
  `RM_TOC_300_399.md` under Shipped. The P3 scan: the 11 published modules in the registry mirror cloned here
  get the same `validate` verdict and errors under 0.8 as under 0.7.2 (three are invalid under both, for
  reasons older than 0.8), and no module there or in `reference_examples/` holds a DOI in `pmid` or an HLA
  name 0.8 refuses.
- **The roadmap files.** `ROADMAP_0_8.md` closed into [history/](history/ROADMAP_0_8.md), and its one
  waiting item, RM28's predicate half, moved to [ROADMAP_0_9.md](history/ROADMAP_0_9.md), the open minor file.
  `PROPOSAL_0_8_PT2` is concluded.

## 2026-11-05 — RM394: the re-derivation's report says what happened, and the remedy each case needs (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **The drift label has seven arms.** An allele the source added (`A` → `A,T`) reads "gained an allele"
  where it read "moved: the source names a different event" (94 subjects of the examples' regeneration);
  an rsID newly named reads "gained an rsID". `SubjectDrift.case` carries the arm (`respelled`,
  `gained_allele`, `lost_allele`, `gained_rsid`, `renamed`, `moved`, `undecided`); `respelled` reads as
  before. The drift warning counts by arm.
- **The derived-layer currency line names the release that is behind**, one line per source. When the local
  snapshot is the release the table recorded, it says `cache pull --only <lane>` first: a re-derivation reads
  the same snapshot and would repeat the line. When the snapshot is current, it says `enrich --rederive`.
- **The carry-forward groups the subjects it kept by why**, each with its remedy; "no source could be asked"
  is said only of subjects nobody could ask.
- One module, `enrich/rederive_words.py`, maps each case to its sentence; a test walks every case.

## 2026-11-05 — RM393: a re-derivation with no snapshot keeps a positional row's back-filled rsID (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`enrich --rederive` no longer erases what it could not ask.** A coordinate-only row's rsID comes from a
  position→rsID map, which only the Ensembl and ClinVar snapshots supply. With neither read (a bare machine
  under `--offline`, or a failed pull), the re-derivation wrote the row `rsid` empty and `source=authored`,
  and the recompiled `weights.parquet`/`annotations.parquet` carried `rsid=null`. A recorded back-fill whose
  map was not read this run (per link: a failed Ensembl pull beside a ClinVar snapshot counts) is now carried
  forward unchanged, so the module recompiles to the same `artifact.digest`. A map that was read and has no
  rsID at the allele still replaces it. Measured on `hfe_hemochromatosis` (audit round 3).

## 2026-11-05 — RM395: the commands the user guides run do what the guides say (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- `just-dna-compiler keygen --out <path>` creates a missing parent directory, as `compile` and `reverse`
  do, instead of a traceback.
- `just-dna-enricher draft-repeats` without `--catalogue` reads the provisioned STRchive lane, as its
  `--help` says and `check-repeat-bands` does.
- `cache pull` ends with what the run left on disk and which lanes had nothing published (`nothing
  pulled; nothing published for: clinvar_gkm`), never *caches available:* and the registry's list, and a
  pull that found nothing published leaves no empty directory for `cache status` to call occupied.
  `cache status` names both routes for an absent lane that can be pulled or built. ENRICHING.md quotes the
  re-run output.

## 2026-11-05 — Docs pass: the user guides re-run against the 0.8 candidate, and 0.8's surfaces added (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

RELEASE_CYCLE § Minors step 8, run at `64c835b9`. Every command in `index.md`, `GETTING_STARTED.md`,
`COMPILING.md`, `CONSUMING.md` and `ENRICHING.md` was re-run on a scratch copy of the module it uses.
Quoted outputs now match the run (`apoe_epsilon`'s digest is `c86809…` with three parquets; its
`content_signature` did not move). Three commands had been wrong as written and are corrected: `hint`
in COMPILING takes a kind and `--file`/`--row`, `hint variant`/`hint citation` take `--rsid`/`--pmid`,
and `draft`/`draft-clinpgx` draft nothing from a no-sale source without `--use`. `scaffold` stubs only
the kinds named with `--kind`.

Added, each with a command that ran: validate's strict switches and the refusals new in 0.8 (COMPILING),
`meta.csv` and `model_organisms.csv` with their table pages, the `studies.csv` columns and the `pmid`
`NONE` + `doi` pair (COMPILING, CONSUMING), what 0.8 added to the artifact including `source_release`
inside `resolution_loci` (CONSUMING), and in ENRICHING `enrich --rederive` after the snapshot switch,
`cache pull --only ensembl`, `SNAPSHOT_REPO_IDS`, the ClinVar-GKM placement witness, the Open Targets
lane and the publisher's `PublishRefused` family. CLAUDE.md's doc map gains the `INTEGRATION_0_8.md` row.

Two guide commands still fail as written because the code is wrong, and are left for the fix rather
than worked around: `keygen --out` into a directory that does not exist raises a traceback, and
`draft-repeats` without `--catalogue` does not find a provisioned STRchive lane although its help says
it does. Both are fixed in code by RM395 (above).

## 2026-11-05 — `hboc_palb2` and `pathogenic_clinvar` regenerated against the split snapshot (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- The two examples the first regeneration withheld are re-derived online now that RM381, RM382 and RM387
  are on `0.8`, so every example that commits a `resolution.csv` answers from
  `ensembl-variation-2026_07_13-vep116.0`. Both pass `validate --strict` and `compile → reverse → compile`
  is a fixed point; neither raises `rsid_placements_disagree`, `positional_identity_contradicted` or
  `derived_row_orphan`. `pathogenic_clinvar`'s `rs613985` resolves again (ClinVar, `11:5226724`).
- **`pathogenic_clinvar` drops one authored row**, the coordinate-only `11:5226762 C>CAAAG`, which dbSNP 157
  now files under `rs80356821` with the same genotype and annotation as the module's own `rs80356821` row.
  Its `content_signature` moves and the module was closed again. The first regeneration's entry below, its
  table and INTEGRATION_0_8 § 1.29 now count all 16 examples.

## 2026-11-05 — INTEGRATION_0_8 names the known issues 0.8 ships with (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **[INTEGRATION_0_8 § 4](history/INTEGRATION_0_8.md#4-known-issues)** lists what 0.8 ships with unfixed, each
  line with its item: RM385 (offline enrich cannot left-align an indel, for 0.9), RM376 (an offline and an
  online fill differ), RM388 and RM390 (parked, each with its return condition), and RM386's first live
  run being the next real snapshot publish. The status section says the release candidate holds every
  item listed as able to land, but the two examples' regeneration and audit round 3.
- RM362's and RM374's `**Residuals**` name RM388 and RM390, their parked remainders.

## 2026-11-05 — RM392: a count beside a registry or table is dropped or compared, in the docs and in code comments (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **A total stated in the comment above a registry must be its size.** `test_source_counted_prose.py`
  walks every module-level registry in the three packages; a bold headline number (`**Nine, and …`) or a
  number before the registry's own noun ("the three states" over `LANE_STATES`) must equal it. Its first
  run found `OVERRIDABLE_TABLES` saying nine over twelve, and `VALID_CAID_OUTCOME` and
  `VALID_RECOVERY_OUTCOME` saying three and four over five.
- **`SCHEMAS.md`'s lists are compared to their registries as sets.** The authored roster gains
  `meta.csv` and drops `gwas_effects.csv` (a derived sidecar its own paragraph leaves out); the overlay key
  table gains `locus_to_gene.csv`, `colocalisations.csv` and `consequences.csv`; the exclusions sentence
  names `ld_pairs.csv`, the third table outside the overlay.
- **`COMPILER.md` describes reverse as it is since RM364 and RM380** (the table's own loci, every column
  but `RESOLUTION_LOCUS_EXCLUDED`), and `pipeline.py` no longer calls two resolution ladders compile-only
  after RM367.
- Stale counts dropped in `INTEGRATION_0_8.md` (the excluded locus columns, the 0.8 parquets), `ENRICHER.md`,
  `tables.py`, `binning_checks.py`, `fact_checks.py`, `civic_vcf.py` and `identifiers.py`. No code path
  or published surface changed.

## 2026-11-05 — RM391: no test reaches the network without `JUST_DNA_NETWORK_TESTS=1`, whichever client it uses (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- The root `conftest.py` fences the transport: `socket.getaddrinfo`, `socket.socket.connect`/`connect_ex`
  and gRPC's channel constructors refuse every host but this machine unless the opt-in is set. The
  error, `NetworkReachedInTests`, names the test and the host, and a test whose body swallowed it fails
  at teardown. `JUST_DNA_NETWORK_GUARD_LOG=<file>` lists every refusal.
- The 31 tests in 7 files that asked ClinGen, Ensembl REST, eutils or the seqrepo proxy, and passed on
  whatever came back, now script those clients or turn the incidental pass off; none lost its point.
- `enricher/tests/test_the_network_is_fenced.py` drives httpx, requests, `urllib`, `huggingface_hub` and
  gRPC into the fence and holds the enricher's imported transports to that set. Nothing for a consumer
  to do: the packages are unchanged.

## 2026-11-05 — RM361, audit round 2: a 410 from a bulk download or a function-style fetch is its lane's `*Retired` (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **A source that retired a file now says so in every lane, not only in the clients.** `net.stream_to_file`
  takes the lane's `*Retired` as a required `retired=` keyword. A 410 raises it with the body quoted and
  "upgrade just-dna-enricher", followed by the file and the lane's own remedy (a release the operator
  picked can be the thing that went), where it raised the lane's outage type ("could not download").
  That covers every bulk-download lane. `clingen.fetch_curation_list`, `gene_validity.fetch_validity_export`,
  `mane_build.discover_current_release` and `acmg.fetch_acmg_page` raise theirs too. The new types are
  `AcmgRetired`, `CivicRetired`, `ClinGenRetired`, `ClinPgxRetired`, `ClinVarRetired`, `ConstraintRetired`,
  `DrugLabelRetired`, `GeneValidityRetired`, `ManeRetired`, `MitomapRetired`, `OpenTargetsRetired`,
  `PubMindRetired` and `StrchiveRetired`, each a subclass of its lane's `*Unavailable`, so every existing
  handler still catches it.
- **`clinvar_gkm.lane_currency` records `retired (…)`** for a 410, where it wrote `unreachable (…)`. The
  placement witness's not-asked sentence says Ensembl REST answered HTTP 410 (a fixed sentence; the
  source's body stays in the log, out of the attested record) instead of "unreachable after retries".
- **Why RM361's guards missed these:** the client roster walks classes, and these were functions; the
  handler walk compared constants, and missed an f-string. Now a walk finds every module-level class and
  function that calls an `httpx` transport, drives each function with a 410, a 503 and a refused
  connection, and asserts the 410's *type*. A second walk checks each `stream_to_file` call's
  `retired=` against its `error_cls`. Record:
  [ROADMAP_HISTORY § RM361](ROADMAP_HISTORY.md), [INTEGRATION_0_8 § 1.26](history/INTEGRATION_0_8.md).

## 2026-11-05 — RM386: a publish refuses a concurrent writer, and a snapshot's description describes the bytes that were sent (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

Every write the enricher makes to Hugging Face now goes through one helper that commits on top of the
revision its plan read (`parent_commit`), and every remote read after that names the revision. A second
publisher or a prune landing in between makes the hub refuse the write, raised as the new
`upload.RemoteMovedError` (a `PublishRefused`), where before it was overwritten unseen; this covers
`upload_module` (the versioned-path check and both commits), `publish_reference_snapshot` (the orphan
check, the retirement listing, the payload and the description) and `cache prune`. A snapshot publish
hashes every file once (`SnapshotPlan.sha256`, with `SnapshotPlan.revision`), checks the tree the hub holds
at the payload commit against those hashes, and only then sends `release.json` as the bytes it read, so a
rebuild during a publish can no longer put the next release's description over this one's rows; a
mismatch withholds the description (`PlanChangedError`). `prune_repo` deletes exactly the listed paths at
`PrunePlan.revision`, and refuses a plan with none; `cache prune --yes` prints `PRUNE REFUSED` instead of a
traceback. Because the library skips an unchanged write without checking the precondition and pins only the
first part of a multi-commit upload, each write also walks the history back to its parent and refuses
when a commit there is not its own. An AST walk holds every hub write to the one helper and every read
to a revision; the tests run on a new `fake_hub` fixture, a repository with a head. → [ROADMAP_HISTORY § RM386](ROADMAP_HISTORY.md#rm386--a-publish-plan-was-not-tied-to-the-bytes-it-sent-or-the-revision-it-read)

## 2026-11-05 — RM389: a locus with a `vrs_spec` and no id survives the round trip (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`resolution_loci` is withheld only when the row's cells rebuild the locus on every column the cell
  rebuild writes.** The comparison was a hand-kept tuple of six that left out `vrs_id`/`vrs_spec`, so a
  locus stating `vrs_spec` with no id (legal) or an id on a row with no `ref` was withheld and reverse
  wrote the value back empty. It now reads `parquets.CELL_FACT_FIELDS`, derived from `_CELL_REBUILT`.
  Reachable only from a table without provenance (hand-filled, reversed from an older artifact, or the
  deprecated path's); an enriched table's loci were already kept. Where it bites, `resolution_loci` is
  filled where it was null, so `artifact.digest` moves; `content_signature` does not.
- Guarded by an equality with `_CELL_REBUILT`, a walk over every carried column, and a round trip over
  every reference example with a `resolution.csv` (`test_reproduced_locus_compares_every_rebuilt_column.py`).
  The 0.8 audit, round 2, class 4.

## 2026-11-05 — RM384: every pulled lane's repository has one public name, the Ensembl lane's included (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

`locations.SNAPSHOT_REPO_IDS` maps each lane this tier pulls to its HuggingFace repository (`org/repo`),
so a consumer pinning `manifest.compilation.ensembl_reference` takes `just-dna-seq/ensembl_variations_split`
from `SNAPSHOT_REPO_IDS["ensembl"]` instead of spelling it or stripping a private prefix (S130). It is the
only place a repo id is written: `SNAPSHOT_REPO_PREFIXES` is derived from it as `datasets/<repo id>/data`,
the `upload.DEFAULT_*_REPO_ID` names stay as aliases of its entries, every `CacheLane.publish_repo` reads
one, and four `--repo` help texts that wrote their default by hand now interpolate it. The private
`download._*_HF_PREFIX` constants are gone; every prefix and pull record is byte-identical to before. A
test asserts the equalities over the walked map and an AST walk over the three source trees refuses a
repo id written anywhere else. → [ROADMAP_HISTORY § RM384](ROADMAP_HISTORY.md#rm384--the-ensembl-lanes-repository-has-no-public-name-on-08-and-every-pulled-lane-spells-its-repository-twice)

## 2026-11-05 — RM387: a positional row at a sibling locus of a one-to-many rsID no longer refuses a valid module (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **RM374's `rsid_placements_disagree` compares against the source's whole answer.** The rows under an
  rsID's own key are the loci its genotype can sit on (the hosting filter runs before they are written),
  while a positional row's rsID is back-filled from the unfiltered answer, so a positional row at the
  sibling locus read as a second placement, `compile --strict` refused, and `--rederive` wrote the same
  table. The rsID-keyed rows now record every place the links offered in a new derived
  `resolution.csv` column, `source_loci` (`chrom:start`, comma-joined; written only where it is wider than
  what the rows place, outside `resolution_signature`), and the check reads the union. A table recorded
  before the column still fires; `enrich --rederive` writes it.
- The parquets' `resolution_loci` struct carries `source_loci`, and `reverse` writes it back, so the
  second lap reads the first lap's answer. `artifact.digest` moves on a recompile of a module carrying
  the struct; `content_signature` does not.
- New `just_dna_format.resolution.source_loci_cell` / `split_source_loci`, the one spelling both tiers use.

## 2026-11-05 — RM383: a re-derivation retires the licence row for a source no resolution row names (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`enrich --rederive` removes a `resolution`-layer licence row whose source no committed row names**
  (`mt_common_deletion`'s `clinvar,resolution`, left behind when its loci moved to the Ensembl
  snapshot), inside the table's commit, with an info line naming it. The compile's `source_row_unused`
  for it goes away. A plain enrich never removes a row.
- The concordance record, rewritten whole on each run that writes it, retires an authority's
  `clin_sig_authority_call` row once no call row names it.
- `licensing.record_table_sources` takes `answered_every_row` (default `False`); every call in the package states it.
- `reference_examples/mt_common_deletion` is re-derived with this in place (`enrich --offline --rederive`,
  as its regeneration ran): the regeneration had run before RM383 merged and kept the row. The row is
  gone, so is the compile's `source_row_unused`, and `resolution.csv` gains RM387's `source_loci` header.
  `content_signature` is unchanged; `compile → reverse → compile` gives one `artifact.digest`. The RM383
  tests plant the old row on their copy.

## 2026-11-05 — RM382: a resolution answer the authored genotype cannot host lets the next link answer, and is never written as an absence (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **A rejected answer no longer ends the chain.** Each link's answer passes the allele-aware filter as it
  arrives; one that every subject of the rsID rejects (one of them rsID-only) is set aside and the next link is asked
  (ClinVar cache, staged answers, live Ensembl, gnomAD). `pathogenic_clinvar`'s HBB `rs613985`, whose only
  split-snapshot locus is `3:159434329 T>G`, now resolves from ClinVar at `11:5226724 CATAACAGCATCAG>C`.
- **An rsID-only subject every link rejected gets no `resolution.csv` row** — this **reverses S85**
  (0.7), which kept the `status=not_found` row beside the "the source HAS these variants" warning; the
  maintainer accepted the reversal on 2026-11-05. INTEGRATION_0_8 § 1.36 and § 2 step 23 say what a
  reader of the table sees now. It stays unresolved; `strict` names
  the rejection in its own arm. `--rederive` drops a recorded `not_found` for it and keeps a recorded
  placement.
- `AlleleMismatch` gains `links` and `placed_by`; `EnrichmentResult.superseded_answers` names each
  set-aside answer and the link that placed the rsID after it.

## 2026-11-05 — RM381: a split-snapshot site is filled ALT by ALT in the caller's spelling, offline too (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **Every reader of a snapshot's `alt` spells each ALT alone** (`alleles.trim_allele`, regrouped by
  `sequences.per_alt_loci`): the Ensembl and ClinVar rsID lookups, REST's `allele_string`, gnomAD's
  variant ids and the three position→rsID readers. The split repo pads every ALT of a site to one ref, and the readers grouped by it,
  so `rs1555461597` was filled as `16:23635706 GTT>G,GT,GTTT`; it is now `G>GT` and `GT>G` (`GTT>G` is the
  2 bp deletion its genotype cannot host), and SHOX's `rs1569493663` regains `C>CAG` beside `CAG>C`. The
  trim reads no reference; left-alignment past it is still online only, so an offline indel piece records
  `left_aligned` unknown.
- **A caller-spelled coordinate back-fills its rsID** from the split rows (`16:23635706 GT>G` →
  `rs1555461597`).
- **A genotype authored in a site's padded frame is read in it**, by trimming its alleles with the same
  helper (`site_verdicts`, both tiers): `GTT/GTTT` names the insertion `G>GT` alone, the compound het
  `G/GTTT` names `GTT>G` and `G>GT`, and the old repo's `AGA/AGAGA` names SHOX's duplication alone. A
  caller-spelled genotype reads as before. No new column or code.

## 2026-11-05 — INTEGRATION_0_8 is finished for downstream to integrate against the branch (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **[INTEGRATION_0_8.md](history/INTEGRATION_0_8.md) now covers every § 1 item from § 2 and § 3**: an upgrade order
  (format, compiler, enricher pins; `uv lock`; the `ensembl_variations` cache moving to the split release;
  recompile; `enrich --rederive` after the snapshot switch), § 2 steps 12–21 for RM267 through RM379, and
  per-consumer lists for just-dna-registry (checked against its M1–M11 map), just-dna-lite,
  just-dna-pipelines, just-dna-agents and the new longevity-loci. The status line is the honest pre-cut one
  (`0.8` at `1007a26d`, not on PyPI, git dependency for testing only), and the file records that consumer
  pre-integration (RELEASE_CYCLE § Minors step 6) was skipped for 0.8 by the maintainer's call. Two wrong
  pointers fixed (RM368 is § 1.27, RM267's `undecided` § 1.18), and RM_TOC's RM364 row now points at § 1.28.
  Docs only.
- **Merged beside RM380 and the examples' regeneration**, it gains RM380 as § 1.34, the regeneration's
  paragraph under § 1.29, and a § 2 step 21 for a tool that parses a reversed `resolution.csv` (the levers
  are step 22 now). Steps 12, 14 and 15 and the § 1.19, § 1.28 and § 1.32 rows say what RM380 carries, and
  the status names what has landed since `1007a26d` and what still can: RM381, RM382, RM383, `hboc_palb2` and
  `pathogenic_clinvar` regenerated, and the second audit round.

## 2026-11-05 — The reference examples' `resolution.csv` regenerated against the split snapshot (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **All 16 examples that commit a `resolution.csv` were re-derived** (`enrich --rederive`) against
  `just-dna-seq/ensembl_variations_split`, release `ensembl-variation-2026_07_13-vep116.0` (the maintainer's
  decision of 2026-11-04): 14 in the first pass, and `hboc_palb2` and `pathogenic_clinvar` once RM381, RM382
  and RM387 had landed on `0.8`. Every rewritten row now records `source_release`, and RM267's, RM270's and
  RM375's columns. Ten ran online (the two later ones among them), because their committed tables held what only an online run produces (an indel
  `vrs_id`, an `rsid_status`, a REST-answered row, or online checks in `verification.json`). Six ran
  offline (marked *off* below), because their tables held nothing an offline run would lose.
- **`content_signature` did not move on any example but `cpic_gene_pairs` and `pathogenic_clinvar`**, where
  an authored row was corrected or removed (below). `compile → reverse → compile` is a fixed point for
  `artifact.digest` and every signature on all 16 (`verification` is outside the round trip by `REVERSE_MANIFEST_EXCLUDED`). Every example passes
  `validate --strict`, no example raises `rsid_placements_disagree` or `positional_identity_contradicted`,
  and the only `authored_event` verdict in the corpus is `rs761191455`'s `same_event` (cpic). Every closure
  survived except cpic's and `pathogenic_clinvar`'s, which were closed again.
- **`cpic_gene_pairs`: NUDT15 `*1` `rs1457579126` is authored at `13:48040977 GA`, no longer at
  48040982.** 48040982 is the HGVS deleted-base position of a one-base deletion in `G AAAAA T`
  (977–983), inside the event and not a VCF anchor. The row now uses the snapshot's left-aligned anchor
  and the `*1` (reference) allele. The README records the edit, since the example keeps no `logs/`.
  `assets/consumer_join` grew its chr13 window to cover the row.
- **`hboc_palb2` and `pathogenic_clinvar` were withheld from the first pass and regenerated after
  RM381.** Re-derived before it, they spelled six multi-ALT indel alleles with the snapshot's shared padded
  `ref` (`16:23635706 GTT>GT`, `11:5226773 TGG>TG`, …), which a `bcftools norm`ed VCF never meets, and
  `test_consumer_join` refused it. With the per-ALT trim every indel keeps its caller spelling, the hosting
  filter leaves out the pieces the authored genotype cannot carry (`16:23634953 CAA>C`, `11:5226773 TGG>T`),
  and no row of `frequencies.csv` or `clinical_assertions.csv` in `hboc_palb2` is orphaned, so neither pass
  was re-run. `pathogenic_clinvar`'s `rs613985` resolves again: both snapshots place it where its authored
  `C/CATAACAGCATCAG` cannot sit, and since RM382 the chain asks ClinVar, which has it at `11:5226724
  CATAACAGCATCAG>C`; `source_loci` names the three placements it saw.
- **`pathogenic_clinvar`: the coordinate-only row `11:5226762 C>CAAAG` is removed, with its `studies.csv`
  row.** dbSNP 157 files that insertion under `rs80356821`, beside the deletion `CAAAG>C` the module authors
  by that rsID with the same genotype string `C/CAAAG`, so the rsID row expanded onto the positional row's key
  and `--strict` refused `Duplicate (variant, genotype)`. The two rows state the same annotation
  (`risk`, `pathogenic`, HBB, `clin_sig=pathogenic`, PMID 29165669), so the positional one went and the rsID
  row covers both events. The example's README records the edit, since it keeps no `logs/`.
- **Seven test files read a shape off an example that the regeneration changed.** Each now builds that
  shape on its copy, so the test still checks what it was written to check. `apoe_epsilon` had no ALT
  (`test_verification_block`'s no-ALT line, `test_opentargets`' whole-release case). `hfe_hemochromatosis`
  had no verification records and no concordance record (`test_verification_record`,
  `test_clin_sig_concordance`). `rs111033563` lacked `G` (`test_studyrow_0_8`'s wrong proxy allele is now
  `T`, the lead's own). `shox_par1` carried a split locus (`test_rsid_placements_disagree` puts the old
  pair back on a copy). And `assets/consumer_join` did not cover cpic's corrected row.

| Example | Subjects | Respelled | Allele gained | rsID filled | Source only | Other derived files rewritten | Digests that moved |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `apoe_epsilon` *(off)* | 2 | 0 | 2 | 0 | 0 | new `licensing.csv` | artifact, resolution, sources |
| `apoe_klvs_meta` | 6 | 0 | 2 | 0 | 0 | `licensing.csv` | artifact, resolution, sources |
| `cpic_gene_pairs` | 62 | 2 | 14 | 3 | 0 | `licensing.csv` | artifact, resolution, sources, **content** |
| `cyp2c19_star_alleles` *(off)* | 35 | 0 | 10 | 0 | 0 | `licensing.csv` | artifact, resolution, sources |
| `cyp2c9_warfarin_grch37` | 5 | 0 | 0 | 0 | 0 | none | none (GRCh37: nothing re-asked) |
| `hfe_compound_het` | 2 | 0 | 2 | 0 | 0 | new `licensing.csv` | artifact, resolution, sources |
| `hfe_hemochromatosis` | 12 | 0 | 4 | 0 | 8 | `sources.csv`, new concordance pair | artifact, resolution, sources, concordance |
| `longevity_studies` *(off)* | 6 | 0 | 1 | 0 | 0 | `licensing.csv` | artifact, resolution, sources |
| `model_organisms` *(off)* | 1 | 0 | 1 | 0 | 0 | `licensing.csv` | artifact, resolution, sources |
| `mt_common_deletion` *(off)* | 3 | 0 | 0 | 0 | 2 | `licensing.csv`, new concordance pair | artifact, sources, concordance |
| `par_boundary` | 3 | 0 | 0 | 0 | 3 | `licensing.csv` | artifact, sources |
| `pgx_slco1b1_simvastatin` *(off)* | 1 | 0 | 0 | 0 | 0 | `licensing.csv` | artifact, sources |
| `pleiotropy_tradeoff` | 3 | 0 | 0 | 0 | 0 | `licensing.csv` | artifact, sources |
| `shox_par1` | 10 | 1 | 2 | 0 | 1 | new concordance pair | artifact, resolution, sources, concordance |
| `hboc_palb2` | 16 | 0 | 5 | 0 | 11 | `licensing.csv` | artifact, resolution, sources |
| `pathogenic_clinvar` | 327 | 0 | 51 | 7 | 249 | new `licensing.csv`, new concordance pair | artifact, resolution, sources, concordance, **content** |

*Respelled*: a subject's locus moved (cpic's two NUDT15 indels; shox's split `rs1569493663` is now the one
locus `X:634689 CAG>C`, which hosts its authored `C/CAG`). *Allele gained*: the snapshot lists ALTs the old
table did not, or the row had none (`apoe_epsilon`, `hfe_compound_het`). *rsID filled*: a coordinate-keyed
subject gained its rsID. *Source only*: the facts are unchanged and the answering link moved (`clinvar` or
`ensembl-rest` to the snapshot). The *sources* signature moved everywhere because each licence row is now
labelled by the release its rows state (RM373). The concordance pair (`clin_sig_concordance.csv`,
`clin_sig_authority_calls.csv`) is a 0.8 `enrich` output, first written into these four examples by
this run. `verification.json` was rewritten on all 16. The new warnings:
`clin_sig_concordance_contested` (three examples with one subject each, and `pathogenic_clinvar` with 21,
4 of them opposed calls, every one between the two authorities themselves),
`verification_findings_recorded` on `hboc_palb2` and `pathogenic_clinvar` (a `dataset_currency` finding:
ClinVar has published `clinvar_2026-11-01` since the snapshot these were answered from),
and on `mt_common_deletion` `source_row_unused`, for the `clinvar,resolution` licence row that no
resolution row uses any longer.

The *Digests that moved* column compares each example against its own 0.7-era table, before RM380,
which landed beside this regeneration and widens the locus struct (the two later rows compare against the
same committed table compiled at `80506f72`, after RM380, so they show only what their regeneration moved): it moves `artifact.digest` again on
20 of the 22 examples, `cyp2c9_warfarin_grch37` included, and moves no signature. The final digests are
measured by the release record at the cut, not read off this table.

## 2026-11-05 — RM380: reverse gives back every resolution.csv column a parquet carries (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

`compile → reverse → compile` now keeps `authority`, `placement_witness`/`placement_verdict`,
`left_aligned`, `source_release`, `caid` and `status` on every `resolution.csv` row a parquet carries,
so a best-effort `ambiguous` pick is no longer laundered into `resolved` by a round trip. The locus
struct (`resolution_loci`, `proxy_loci`) is derived from `ResolutionRow` minus
`parquets.RESOLUTION_LOCUS_EXCLUDED`, a map naming each left-out column with its reason, and a test walks
the model against the two. A key whose locus holds any of those columns keeps its loci, so a cleanly
resolved module carries them too. Reverse's `resolution.csv` header is derived from the same list; its
`variants.csv`/`studies.csv` headers and the enricher's `frequencies.csv`/`gene_metrics.csv` headers are
held to their models by equality tests. `compile --strict`'s refusal for an authored rsID↔coordinate pair
the table contradicts now says the table's position is carried and the next compile reaches the same
finding, instead of saying it is lost. 20 of 22 reference examples get a new `artifact.digest`; no
`content_signature` or `resolution_signature` moves. → [ROADMAP_HISTORY § RM380](ROADMAP_HISTORY.md#rm380--a-hand-kept-struct-mirrored-resolutionrow-with-nothing-asserting-the-two-agree-so-reverse-dropped-every-08-provenance-column)

## 2026-11-05 — RM373 amendment: a row Ensembl REST witnessed contributes REST's release (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **The placement witness's release map covers every witness.** It named ClinVar and ClinVar-GKM and
  predated the REST witness, so a REST-witnessed row stated no release for it; the REST witness now asks
  `/info/data` once (or reuses the live link's answer), and both release maps, by link and by witness,
  refuse to drift from their registries. The `ensembl` licence row of such a run is still withheld: the
  snapshot and REST spell one Ensembl release two ways.

## 2026-11-05 — RM379: every authority the concordance record names has its licence row (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`enrich` records ClinVar's and PubMind's terms at the new `clin_sig_authority_call` layer** for each
  authority a `clin_sig_authority_calls.csv` row names and that was consulted, inside that table's commit,
  `dataset` labelled by the release the rows state. An authority nobody asked writes none; CIViC, whose
  checks write no table row, writes none. The compiler does not corroborate the layer (its `authority`
  column admits `manual`), so the new rows raise no `source_row_unused`.

## 2026-11-04 — RM373: every resolution row names the release that answered it, and no label speaks for a table two releases answered (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`resolution.csv` gains `source_release`**: the release of the link that answered the row, as the lane
  states it (`ensembl-variation-2026_07_13-vep116.0` from the split repo's manifest, `clinvar_<date>`, live
  REST's `ensembl_116` from `/info/data`; none for gnomAD, whose `gnomad_r4` names a release line). Written
  only by the run that answered the row,
  never back-filled; `--rederive` stamps every row. Outside `resolution_signature`; `reverse` writes none.
- **Every derived pass labels its licence row by the committed table** (`licensing.record_table_sources`):
  the one release its rows state, withdrawn when they state two or any states none. `enrich` and four fact
  passes left `dataset` blank; five more kept their first run's label forever. A row is labelled by its
  source's own release, never by the day it was asked: `gwas` reads the Catalog's from `/api/search/stats`,
  the AlphaGenome atlas states none (`alphagenome_atlas`), `assertions` uses `clinvar_dataset_label` (an
  unstated release is `clinvar`, no longer `clinvar_unknown`), and `gene-metrics` reads the snapshot's own
  `release.json` rather than a constant.
- **`rsid_coordinate_agreement.release` is withheld over a mixed table**, with the count of rows another
  release, or no recorded release, answered. The probe's case (an all-old table re-enriched against the new
  snapshot without deleting it) now reads null and says why. Rows live REST answered are not counted
  against the snapshot's label.
- **A derived table's source publishing past it never makes `strict` refuse**
  (`@a-source-recuring-is-not-a-strict-matter`): on every layer but `annotation` the currency finding warns
  in both modes and names `enrich --rederive`; only a drafted layer refuses and says re-draft.

## 2026-11-04 — RM375: two spellings of one indel are one event, judged by the enricher and trusted by the compiler (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`enrich` records whether an authored coordinate spells the resolved event**: `resolution.csv` gains
  `authored_event` (`same_event` / `different_event` / `undecided`), written against the reference where
  the authored `chrom`/`start`/`ref` differs from the locus, and `judged_coordinate`, the coordinate it
  judged, so a verdict never outlives an edit or speaks for another table's row. NUDT15's `rs761191455`, authored at the old
  snapshot's `13:48041104` and placed by the new one at `13:48041103 T>TG`, reads `same_event` online and
  `undecided` offline.
- **The compiler reads the record and judges nothing itself.** A recorded `same_event` draws no
  `positional_identity_contradicted` and no `rsid_coordinate_disagrees`, and fills only `rsid`/`chrom`;
  `undecided` keeps the finding without accusing either side. The verdict rides `resolution_loci` through
  `reverse`.
- **`rsid_coordinate_agreement` no longer reads an insertion's one-base `ref` as a substitution**, so a
  respelled indel is agreement online and undecided offline, never a finding.
- **`--rederive` says respelled, moved, or undecided**: `SubjectDrift.respelled` is three-valued, and a
  change this run cannot settle (no `vrs_id`, no reference read) is warned apart from the drift.
- **One judge** for every comparison of two spellings, `just_dna_enricher.events`, with a registry test
  and an AST walk over its callers.

## 2026-11-04 — RM374: one rsID placed two ways in one resolution.csv is reported, and refused under strict (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`rsid_placements_disagree`, a new warning code.** `read_resolution` asks, for both `validate` and
  `compile`, whether a `resolution.csv` places one rsID at one `(chrom, start)` under its own key and at
  another under a positional key whose rsID was back-filled: what merge-not-clobber leaves when a module is
  enriched before a snapshot moves and again after it. The 0.8 migration probe's `rs761191455`
  (`13:48041104 G>GG` beside `13:48041103 T>TG`) now draws it. The sentence names the rsID, each answer, the
  releases (`ResolutionRow.source_release` when rows record it, else `releases not recorded`) and the remedy,
  `enrich --rederive` or a deleted `resolution.csv`. A warning in `best_effort`; `compile --strict` and
  `validate --strict` refuse.
- **One key is one answer.** A one-to-many rsID, a pseudoautosomal pair and a multi-ALT locus split into
  pieces at one `start` (`shox_par1`'s `rs1569493663`) never fire; no reference example does. Where the table
  cannot tell one answer from two (no row keyed by the rsID itself, one key against itself, two spellings the
  enricher judged `left_aligned` true and false) the check withholds.
- **A resolved allele refusal names the stale reading.** `genotype_allele_not_at_locus` and
  `effect_allele_not_at_locus`, on alleles an external source put in `resolution.csv`, add that the row may predate the snapshot,
  name the release it records (or `release not recorded`) and give `--rederive` as the remedy. The probe's
  `rs646776` `A/C` refusal blamed only the author or ClinVar.
- See [COMPILER § One rsID, one placement set](COMPILER.md#one-rsid-one-placement-set-rm374-08) and
  [INTEGRATION_0_8 § 1.30](history/INTEGRATION_0_8.md#130-one-rsid-one-placement-set-in-resolutioncsv-rm374-one-new-code).

## 2026-11-04 — RM376: why one rsID fills three ALTs offline and one online on the same snapshot (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **No code change.** The 0.8 migration probe saw `rs746071566` filled with three ALTs offline and one
  online from one split snapshot. The snapshot, Ensembl REST and dbSNP 157 all carry the same three
  alleles at one site, and the resolver groups them correctly. The difference is RM270's rule: online,
  each ALT is left-aligned against the reference and the piece the row's genotype names is written;
  offline there are no reference bases, so the locus is written whole with `left_aligned` left unknown.
  `enrich --rederive` online respells such a row. Closed in
  [ROADMAP_HISTORY § RM376](ROADMAP_HISTORY.md#rm376--one-rsid-three-alts-offline-and-one-online-on-the-same-snapshot-not-a-misread-rm270s-reference-dependent-spelling-rule).

## 2026-11-04 — RM377: the two refusals only `strict` adds have published phrases (patch, on `main`)

**compiler** — `errors` carries no code, so a consumer telling one strict refusal from another reads its
words. The two refusals `strict` adds rather than promotes now have phrases that are API, published in
COMPILER.md's *Warning texts a consumer keys on*: `have unresolved genomic positions after resolution`
(resolution left rows without a coordinate) and `whose coordinates the enricher diagnosed as another
assembly's` (the module's rows contradict its `genome_build`). Both open with `strict compile: `, which
nothing else opens with. A test reads the phrases from that table and walks the source, so a third such
refusal cannot ship unpublished. No message, field or identity moves. Coded errors are RM378, a minor.

## 2026-11-04 — RM372: the enricher reads the Ensembl snapshot from its new repo, and never serves two releases as one (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`ensure_snapshot` pulls `just-dna-seq/ensembl_variations_split`** (dbSNP 157, VEP 116, one row per ALT,
  left-aligned indels), prepare-annotations' release of 2026-11-04. Every lane's repo is a row of
  `download.SNAPSHOT_REPO_PREFIXES`.
- **A cache pulled from the old repo is re-pulled by `cache pull`**, never returned as current: the file names
  are the same, so the pull record's `repo` is what tells them apart. `enrich` still reads such a cache as the
  older release it is.
- **The release's `manifest.json` is pulled first and attests every file**: a kept or downloaded file whose
  size and sha256 differ is refetched or refused. A cache holding a `data/` file its manifest does not attest
  (old chrMT beside new chr21), or lacking one it attests, is withheld whole by the resolvers, with a
  warning naming the files and which of the two it is.
- **`cache status` and `rsid_coordinate_agreement.release` name the release** (`ensembl-variation-2026_07_13-vep116.0`),
  read from the manifest by `locations.ensembl_release_label`.
- **No test reaches the real HuggingFace hub unasked** (`@no-test-reaches-the-real-hub`): an autouse fence in the
  enricher conftest, after a test re-pulled six chromosomes of a shared cache on this branch.

## 2026-11-04 — RM364: `reverse` gives back everything the compile carried, or names why not (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`provenance.json` and the logs come back.** A compile copies both into the artifact and hashes
  them into `manifest.provenance` / `manifest.logs`; reverse copied back only the README and logo, so
  the second lap's manifest had neither. All four now go through one list, `reverse.shipped_files`, each
  copied byte for byte after a hash check; a file that disagrees with its record, or a name that leaves
  the module directory, is not copied.
- **Every manifest field is on one side of a registry.** `REVERSE_MANIFEST_RECONSTRUCTED` and
  `REVERSE_MANIFEST_EXCLUDED` (with a reason each) cover every `ModuleManifest` and `Compilation` field,
  asserted by a walk over both models. The corpus sweep and the every-field fixture compare
  `reconstructed_projection` lap against lap, which replaced two hand-kept projections that both missed
  logs and provenance.
- **A variant row is rebuilt from what the table said.** `weights.parquet` and the three positional
  parquets gain `resolution_loci`, the loci `resolution.csv` files under each row's authored key (the
  `proxy_loci` shape), kept wherever the row's own cells would not rebuild them and null on a cleanly
  resolved row. Reverse used to rebuild a row the fill
  left alone from its own cells, losing the rows the fill did not take and writing the **authored**
  coordinate back as a resolution fact: the contradiction went silent on the second lap and
  `resolution_signature` moved. Two positional matrix cases `strict` accepts, and five weights-side cases
  it refuses, are now fixed points. Every module carrying `variants.csv` or a positional table gets a new
  `artifact.digest` on recompile (a new column); `content_signature` does not move.
- **No `resolution.csv` comes back for a module that read none** (`grch37_build`, `mt_heteroplasmy`,
  `cyp2d6_structural`), so the second lap no longer publishes a signature and VRS coverage the first did
  not. `resolution_signature` is now compared from the first lap on every reference example, with no
  exemption; `cyp2c9_warfarin_grch37` was the one the GRCh37 exemption hid (RM69, addendum).
- **`reference_examples/cpic_gene_pairs` has its NUDT15 `*1` row `rs1457579126` back**, removed while the
  example was built because of this defect; re-enriched (`enrich --strict`, which added the ClinVar
  licence row for the placement's witness) and re-closed.
- Not fixed, and named in `REVERSE_MANIFEST_EXCLUDED`: the second lap's warnings, which lose the
  attestation and the resolution provenance reverse discards. On eight examples that provenance
  (`authority`, `placement_witness`) is why the second lap says a `licensing.csv` source is unused.

## 2026-11-04 — RM362 (amended): a fact row at the resolved spelling of an identity the module carries is not an orphan (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **A position is every spelling the module's own `resolution.csv` gives a carried identity.** A row authored at one
  spelling of an indel (CPIC's right-shifted NUDT15 allele) and the table placing its rsID at another (Ensembl's
  left-aligned one) are one place, and the frequency pass asks gnomAD at the table's. `module_subjects` now joins every
  usable locus the injected table files under a row's `variant_key` or `rsid`, on the module's build, so
  `frequencies.csv`, `clinical_assertions.csv` and `studies.csv` rows there are no longer orphans. Only the injected
  table counts, only where the fill reads it (GRCh38, resolution on), and a `not_found` row places nothing.
- **BA1 and the study facts reach the same spelling.** `clin_sig_contradicts_frequency` now fires for a pathogenic
  variant whose common frequency sits at the table's spelling, and a coordinate-only study there feeds the variant's
  `weights.parquet` study columns (a variant `strict` refuses for the contradiction). A row the table placed keeps its
  own locus only, and one the table places at several other positions keeps its own only, so no row is handed a
  locus it may not mean. BA1 reports a variant once per ALT when both spellings carry a frequency.
- New in `just_dna_compiler.compiler.subjects`: `identity_placements`, `row_positions`, `position_key`,
  `ModuleSubjects.resolved_positions`; `resolution.usable_loci` is public. No reference example gains or loses a warning.

## 2026-11-04 — RM368: a module publish sends exactly the bytes it checked, and every dry run runs the real run's checks (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher** — what the publisher plans, checks and sends is now one reading of the disk.

- **The plan's bytes are what is sent.** `UploadPlan.sha256` records every planned file's hash,
  `manifest.json` from the bytes it was parsed from. After the versioned-path check each file is read
  once more, compared, and those bytes are committed through `create_commit`; a file that changed in
  between (a recompile still writing) raises `PlanChangedError` before either commit. It used to be
  re-read by `upload_folder` after the check.
- **A malformed declared field refuses.** `artifact.files` that is not a list, a `sha256` that is not
  a string, a `logs`/`logo`/`readme`/`provenance` of the wrong shape used to read as absent and drop
  the check it feeds; the plan now refuses, quoting the field. Absent or `null` still withholds. A
  whitespace-only `name` names no file.
- **The manifest itself is compared at the versioned path.** The same data under a new title replaced
  the published manifest of a version without `--force`; the refusal now names the dotted paths that
  differ.
- **Every dry run rehearses.** `upload --dry-run` reads the published manifest of the version
  (read-only, anonymous without a token) and refuses as the real run would; every snapshot
  `publish --dry-run` runs the orphan check that two of them ran and the rest skipped.
- **One error family**, `upload.PublishRefused`: `ModuleNotPublishable` and `SnapshotNotPublishable`
  (still `FileNotFoundError`s within 0.8), `PlanChangedError`, and the collision and orphan types
  re-based under it. `cpic publish` and `clinpgx publish` print a refusal as one line instead of a
  traceback. INTEGRATION_0_8 § 1.27. No format or compiler change, and no identity moves.

## 2026-11-04 — RM267: Ensembl REST is the placement's third witness online, so S117's `rs8176719` is withheld against the real witnesses (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher, format (a description)** — For an rsID the Ensembl snapshot placed, with an allele that is
not a substitution, and that neither the ClinVar snapshot nor ClinVar-GKM holds, an online `enrich` now
asks Ensembl REST where it sits (through the run's resolver and RM268's anchored path) and compares the
answer by RM267's ladder. REST places `rs8176719` (ABO O1) at `9:133257521 T>TC`, the snapshot at
`9:133257520 G>GC`, so the rsID is withheld with both placements named; before, neither loaded witness
held it and it was counted as one witness. The witness is named `ensembl` on the row
(`placement_witness`), the licensed source `sources.csv` already carries. REST is Ensembl, so the
comparison is **self-consistent, not independent**: the `placement_agreement` record names its checked
side `ensembl` once REST answered, so `independence` reads `self_consistent` (REST alone) or is withheld
(REST beside ClinVar), and an rsID only REST agreed with stays in the one-witness count. A REST request
unanswered after its retries is *not asked* for that rsID and counted in `detail`; `--offline` asks
nothing. The REST leg of `EnsemblResolver.resolve_rsid` now retries a 5xx and a 429, and a 429 left
after the retries is unreachable rather than "no record". New: `verification.ran(reported_by=)` and
`skipped(reported_by=)`, `EnsemblResolver.resolve_rsid_rest` (REST's half of `resolve_rsid`),
`PlacementCheck.self_consistent`/`not_asked`/`reported_by`/`placed_by`,
`placement.live_witness_subjects` and `ask_live_witness`. No new column, no warning code. INTEGRATION_0_8 § 1.18.

- **An injected resolver without `resolve_rsid_rest` no longer kills the run.** `enrich(resolver=)` asks
  for `resolve_rsid` only (`ensembl.RsidResolver`); REST's mapping is an optional capability
  (`ensembl.RestWitness`), asked where the resolver has it. A host resolver written before 0.8 (the
  shape just-dna-marketplace's own test fake has) raised `AttributeError` at the first eligible indel;
  now REST is not asked for that run, the rsIDs are counted (`PlacementCheck.not_asked`, with
  `not_asked_reason` naming the missing method in `detail`), and one warning says why. The class was
  hunted across `enrich`'s other injected collaborators: `gnomad_client.resolve_rsids`,
  `grch37_client.reference_bases`/`variants_at` and the `release_probes` callables are each their
  parameter's original contract, and `non_nucleotide_rsids` was already read by `getattr` (RM272).
- **`resolve_rsid` no longer asks the retired beta GraphQL surface before REST.** Probed 2026-11-04:
  `beta.ensembl.org/api/graphql/variation` answers 301 to `www.ensembl.org`, where the query no longer
  validates and a bare rsID is `VARIANT_ID_NOT_FOUND`; it never answered one, so it cost a request per
  rsID. The leg is removed with `EnsemblSettings.graphql_endpoint` and `human_genome_id`;
  `resolve_rsid` is REST alone and every row it writes says `ensembl-rest`. `ensembl-graphql` stays a
  readable `source` value (rows written before 0.8) and keeps its `ensembl` authority. The other
  clients' endpoints were probed the same day, redirects unfollowed: GenCC's bulk download answered 301
  (`search.thegencc.org` → `thegencc.org`) and `gene_validity.DEFAULT_GENCC_URL` now names the new
  host; every other one answers where it is named (ClinPGx's 303 and ClinVar-GKM's directory 302 are
  hops to files that answer 200).
- **The REST rung is paced and honours `Retry-After`.** `EnsemblResolver` holds a `PacingGate`
  (`EnsemblSettings.interval`, 0.1 s against Ensembl's published 15 req/s; injectable as `gate=`) and
  waits on it once per attempt, so a host's shared resolver is really paced (just-dna-marketplace's
  pacing table already said it was). A retried 5xx or 429 waits at least the answer's `Retry-After`
  (`net.wait_retry_after`, `net.retry_after_seconds`: delta-seconds or an HTTP-date); one past
  `net.RETRY_AFTER_CEILING` (10 s) is not retried (`net.retry_if_transient_within`), and the resolver
  asks nothing, answering could-not-ask, until the time the server named.

## 2026-11-04 — RM361: a failed, retired, unread or undecided answer is never recorded as a definite one (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **A 410 is `retired`, never `unreachable`.** Every `*Retired` error carries `net.EndpointRetired`, and every
  handler that records why a question went unanswered reads it with `net.could_not_ask_reason`. A client
  whose contract is a withheld value (Crossref, the PMC id converter, BioC, GRCh37 REST, Ensembl, the ClinGen
  Allele Registry) mixes in `net.Withholding` and says it through `retired` without raising. `retired` is a
  new member of `VALID_VERIFICATION_SKIPS` and of `VALID_FULLTEXT_STATUS` (asked again on the next run);
  LitVar's coverage reasons gain `index_retired`.
- **"No copy" and "no record" are one named status per client.** A fulltext route's 404 and BioC's recorded
  "no result" body are `absent`; a 429, any other 4xx, a 200 that is not JSON or not a JATS `<article>` are
  `unreachable`. Ensembl REST's and GRCh37 REST's 400 are their "nothing there"; every other status is
  could-not-ask. The Hub's own not-found errors are `SnapshotNotPublished`; a timeout or a refused token is
  the lane's failure, and `cache pull` counts it. Those routes retry a 5xx and a 429.
- **A body of another shape is could-not-ask**: an esummary with no summary block (it made every uid "no
  such document"), an OLS4 or HGNC body without its answer block, a Registry body that is not an allele.
- **Open Targets answers only from datasets it read whole** (`opentargets.read_is_complete`, `READS`): a
  partial or unstated snapshot replaces no row, names unmatched keys `not_read` rather than
  `not_in_release`, and leaves the posterior as it was; `strict` refuses either.
- **gnomAD's per-alias errors are unanswered, not `not_found`** (`GnomadClient.unanswered`,
  `FrequencyResult.unanswered`); a CIViC read short of its stated total withholds "rejected or withdrawn";
  an unparsable `studies.csv` is no longer `nothing_to_check`; an Atlas `UNIMPLEMENTED` on an SNV is
  `AtlasRetired`; a CPIC table with no stated count refuses; a reference read that fails is `unread`, and
  all failing is `unreachable`; a dbSNP outage is a skip of `rsid_currency`, not `ran(findings=0)`.
- **An undecided `provenance_regex` withholds `quotes_found`** instead of counting a quote checked and
  missing; a Europe PMC flag the record does not state is `None`, not closed.
- **An absent cell is never formatted into an identifier.** `just_dna_format.base.coordinate_key` writes an
  absent `ref` as an empty segment (`13:48037749`, `13:48037749::A`), and a release a ClinGen or GenCC file
  did not state is withheld from the `dataset` label (`net.release_dataset`) instead of spelled `unknown`.
  The nine `:None` keys in `reference_examples/cpic_gene_pairs/resolution.csv` are corrected, which moves
  that example's `haplotypes.parquet` and its `derived` hash (`content_signature` unchanged): a corrected
  derivation the 0.8 cut's release record declares.

## 2026-11-04 — RM362: the orphan checks, `stats.genes` and the enricher agree on which genes and loci a module is about (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **One answer, `just_dna_compiler.compiler.subjects.module_subjects`**, over two rosters derived from the table
  registry: `MODULE_GENE_TABLES` (`variants.csv` and every gene-bearing table kind) and `MODULE_LOCUS_TABLES`
  (`variants.csv` and every positional table kind). `model_organisms.csv` is on neither.
- **The five derived-row orphan checks** (`gene_metrics.csv`, `gene_validity.csv`, `frequencies.csv`,
  `clinical_assertions.csv`, `gwas_effects.csv`) read it instead of `variants.csv` alone. A diplotype-scored APOE
  module no longer warns that its own `gene_metrics.csv` row names "a gene this module never mentions", and a module
  without `variants.csv` is now checked rather than skipped. Each keeps its join and its sentence.
- **`study_variant_orphan`** reads the locus roster, so a study on a `heteroplasmy.csv` locus is carried; its tail names
  the roster's tables. The meta arm is gone: a member reaches rows already on the roster.
- **The overlay's `resolution.csv` reachability** counts a positioned row of a positional table, which `reverse` writes
  back: a correction aimed at one is no longer "no artifact of this module can carry" on lap 1 only.
- `manifest.stats.genes` and the enricher's `module_genes` call the same function; neither answer moves.
- Measured on every reference example: no warning gained or lost, `stats.genes` unchanged.

## 2026-11-04 — RM371: the enricher no longer warns at import under tenacity 9.2.1, and floors it (patch, on `main`)

**enricher** — Importing any retried enricher client under tenacity 9.2.1 printed `DeprecationWarning:
The 'initial' parameter is deprecated, use 'multiplier' instead`, once per `@retry` site. All 18 sites
now pass `multiplier=`, with the same backoff timing. **The dependency floor moves to
`tenacity>=9.2.1`**, the first release that has `multiplier`. An install that also caps tenacity below
9.2.1 now fails to resolve rather than importing. just-dna-lite, just-module-creator and the marketplace
all accept 9.2.1, and dagster does not depend on tenacity. No format or compiler change, and no identity
moves.

## 2026-11-04 — RM370: a pass that answered nothing leaves no table behind (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **An enrichment pass with no subject to ask about writes no sidecar, and so no licence row.** Seven
  writers left a header-only table instead: `enrich`'s `clin_sig_concordance.csv` and
  `clin_sig_authority_calls.csv` on a module with no `clin_sig` cell; `frequencies.csv` and `clinical_assertions.csv` when every resolved row is
  off-build; `gene_metrics.csv` (both the constraint and dosage passes) and `gene_validity.csv` on a
  module with no gene; and `literature.csv` when every citation is DOI-only. One predicate,
  `layout.nothing_to_write`, now sits in front of every enricher sidecar writer.
- **A table already on disk is still the pass's to empty.** The concordance record still clears a
  subject the authorities stopped contesting, and a merge pass still prunes rows whose variant was
  deleted; only the creation of a file that says nothing is withheld. Two empty tables are still
  created on purpose: `resolution.csv` when `enrich` placed nothing (every later pass needs it to run),
  and a concordance record the module's `overrides.csv` answers (so the answer still compiles to
  `overlay_answer_vindicated`).
- **`cpic_gene_pairs`, `longevity_studies` and `model_organisms` lose their header-only concordance
  pair**, so their compiled artifacts carry no empty `clin_sig_concordance.parquet` /
  `clin_sig_authority_calls.parquet`. The manifest already reported no concordance block for them.
- Guarded by a test running every `DERIVED_PRODUCERS` pass on a module that gives it nothing to answer
  (runner set equal to the registry), and an AST walk asserting every enricher CSV writer calls the
  predicate.

## 2026-11-04 — RM369: a snapshot build that dies before its last write leaves no `release.json`, never the previous build's (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **Every builder withdraws `release.json` before its payload moves and writes the new one last.**
  `just_dna_format.snapshot.begin_snapshot_write(dir)` removes the record and returns a `SnapshotWrite`
  whose `commit(release)` writes it; all sixteen builders and `opentargets subset` go through it, opened
  immediately before the first payload byte moves, so a fetch or parse that fails earlier leaves the old
  snapshot whole and described. Before, a crash between the payload swap and the record left new bytes
  described by the previous build, and every reader (the `cache status` label, `SourceRow.dataset`, a
  child's parent pin) believed it. Now the worst case reads as an unstated release and is withheld.
- **ClinVar's citations half withdraws its own block only** (`begin_block_write(dir, "citations")`),
  so the records' provenance is never touched; `clinvar_build._merge_release_block` is gone.
- **AlphaGenome AVI and CIViC write `LICENSE.txt` before `release.json`**, the order
  `SNAPSHOT_ROOT_FILENAMES` states; both wrote the record first.
- **`SnapshotRelease` types the four keys readers act on**: `parts_read` and `parts_total`
  (`dict[str, int]`, Open Targets), `source_release` and `vrs_version` (`str`, ClinVar-GKM). A value of
  the wrong kind in an old `release.json` now costs that key (read as unstated, with the existing
  warning) instead of raising in the Open Targets pass or being stringified into a VRS comparison.
- Guards: an AST walk asserting the builders opening a write equal the builders and none names
  `write_release`; a reader walk over all three tiers refusing an untyped release read; and every
  builder run offline with its describe step failing.

## 2026-11-04 — RM367: `validate` and `compile` reach one verdict, and a refused compile writes nothing (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **One resolution step for both commands.** `validate_spec` now runs the compile's own resolution step
  (`compiler/resolution_step.py`), so `validate --strict` refuses what `compile --strict` refuses on a
  GRCh37 rsID-only module, under `--no-resolve`, for `locus_cannot_host_genotype`,
  `rsid_coordinate_disagrees` and a post-resolution duplicate, and the pre-flight emits every warning code
  the compile does (expansion, labels, ploidy on a resolved MT/Y row, the derived-table orphans, BA1,
  `source_row_unused`, `log_file_not_shipped`). `validate_spec` takes `ba1_threshold`; the `validate`
  command takes `--resolve/--no-resolve` and `--ba1-threshold`.
- **`--no-resolve` reads nothing it says it skipped.** The table is no longer overlaid, VRS-verified (a
  tampered id refused), counted into `vrs_alleles_identified`, or used for allele membership; the
  artifact equals the one the spec compiles with the table deleted.
- **No refusal after the first write.** A malformed `provenance.json`, logo or readme, and every
  derived-table refusal, now refuse before `output_dir` is created (a non-UTF-8 `provenance.json` raised).
  `compiler/check_paths.py` rosters the checks one path asks; `test_check_paths.py` holds the roster, the
  refusal placement and the flag forwarding as equalities over the code, and `test_one_verdict.py` holds
  verdicts and codes over the reference examples and a bad fixture per instance. No new warning code. Consumer
  note in [INTEGRATION_0_8.md](history/INTEGRATION_0_8.md) § 1.23; the instance list is in
  [ROADMAP_HISTORY.md](ROADMAP_HISTORY.md) under RM367.

## 2026-11-04 — RM363: a gene, drug, DOI, PMID and contig compare by one rule in every tier (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

The 0.8 audit's class B2 (`@one-normalizer-two-spellings`). What now works:

- An `Apoe` diplotype is reached by its `APOE` allele in `meta_resolved.parquet`, and `diplotypes[gene=apoe]`
  matches `APOE` rows; the phase checks, the derived-row orphan checks and `manifest.stats.genes` treat a
  gene written in two cases as one gene.
- `chr12` on `studies.csv`, `haplotypes.csv`, `pharm_variants.csv` and `heteroplasmy.csv` (and the four
  derived tables) is stored as `12`, the way `variants.csv` has stored it since 0.5, so a coordinate study
  no longer false-orphans against its coordinate variant. Nothing that validated stops validating.
- `Azathioprine` and `azathioprine` are one `(sex, drug)` scope in `meta_resolved.parquet`, and a new warning,
  `meta_member_drug_disagrees`, says when a drug-scoped meta row's member reaches rows about another drug.
- `duplicate_study_citation` treats `[PMID: N]` and `N`, and a DOI with or without trailing punctuation, as
  one citation (`spec.citation_key`); the literature pass keys a DOI-only row by the same token as its
  PubMed path.
- The enricher compares an authored gene or drug with PharmVar, ClinPGx, the drug labels, ClinGen, GenCC
  and HGNC by the same keys, and the drafters' `--gene`/`--drug` filters do too.

The mechanism is `just_dna_format.spelling` (`COMPARISON_KEYS`, `comparison_key`, `ChromCell`), with three
guards: a model walk asserting the set of gene/drug/DOI/contig fields equals the registry and every `chrom`
field folds; an AST walk over the compiler and the enricher asserting no site compares one of them raw
(six sites comparing one source's own records are listed with their reason); and an AST walk refusing a
hand-typed `.lower()`/`.casefold()` on one, and `DOI_PATTERN` outside the module owning the DOI rule.
Gene and drug cells stay as written. The duplicate-row refusal folds only on a table new in 0.8 (`meta.csv`,
`model_organisms.csv`), where no published module holds a row it would refuse. Consumer view:
[INTEGRATION_0_8 § 1.22](history/INTEGRATION_0_8.md).

## 2026-11-04 — RM366: a column that means nothing without its companion is refused half-stated (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **Refused at load, on columns new in 0.8:** `gwas_effects.csv` `posterior_probability` and
  `fine_mapping_method` (both or neither); `colocalisations.csv` `h4` or `clpp` without `method`;
  `resolution.csv` `placement_witness` and `placement_verdict` (both or neither).
- **One mechanism.** Each model declares `_PAIRED_FIELDS` (`base.Companion`: a field and the columns one
  of which it needs), and one validator on the `base.PairedFields` mixin enforces every declaration.
  `paired_fields(model)` reads them, the element-rule pair included. The eight pair validators written by
  hand (`quality_from`/`min_quality`, `confidence`→`confidence_unit` on two tables,
  `sample_size`→`sample_unit`, `stratum`/`stratum_level`, the copy-number modifier, `source_element`,
  `trait_role`) are now declarations: the same rules, one message shape —
  `<field>=<value> is set and <companion> is empty — <why>`, each rule keeping its own explanation, so a
  consumer that matched an old full sentence should match the explanation.
- **A new warning code, `paired_field_half_stated`,** for a pair a published module may already hold:
  `effect_size` with no `effect_measure` on `variants.csv` or `studies.csv`. Reported once per table and
  column, in both modes, never refused.
- **The `opentargets` pass withholds** a posterior or a colocalisation statistic whose method the release
  left empty, rather than stopping on the refusal, and counts the posterior as its own reason
  (`PosteriorCounts.method_missing`); 26.09 has none.

## 2026-11-04 — RM365: the registry guards that were floors or subsets are equalities, and the registries they guard name what they describe (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`DERIVED_PRODUCERS` names every check its passes write.** `resolution.csv`'s `enrich` producer
  gains `placement_agreement`, `published_refutation` and `evidence_status_currency`; `literature`'s
  gains `provenance_quote`. Each command's claimed checks now equal what its modules pass to
  `ran`/`skipped`, read by one AST walker the vocabulary-wide emitter guard shares.
- **The first-seen guards measure.** The model registry is held equal to every pydantic model the
  format package defines (less the documents the tooling writes and two named bases) instead of
  `>= 31` models; `_RELEASES` equals the release tags plus the uncut version (it lacked 0.7.1–0.7.3);
  and every field's `since()` must equal the first tag whose model carries it, measured from the tags'
  own sources. All 538 declarations hold, `ResolutionRow.vrs_spec`'s `0.5.0` included.
- **`COMPILER.md`'s `ARTIFACT_PARQUETS` diagram** drew 26 of the 30 names, partly out of order; it is
  now the tuple, compared in order by `test_counted_prose.py`, and the `_INPUT_FILES` bullet (which
  lacked `meta.csv` and `model_organisms.csv`) is compared as a set.
- **Every `*_FACT_FIELDS` tuple partitions its model**: a column is in the fact set or named, with its
  reason, in the comment above the tuple. Fifteen columns sat outside their signatures with no word
  about them; each now has its documented reason, and `literature.csv`'s `doi_exists`/`doi_checked`
  say that none was ever recorded. No tuple changed and no signature moves.
- Three more guards narrower than their claim: the sidecar-path roster (seven derived tables behind) is
  derived from the producers, the validate/compile parity cases equal the injected tables, and the
  vocabulary-closedness walk measures the shared vocabularies it skipped.

## 2026-11-04 — RM28: a `meta.csv` row can be scoped to a drug, so one phenotype pair states each thiopurine's recommendation (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`meta.csv` gains an optional `drug`** (`MetaRow.drug`, free text as on `diplotypes.csv`, first in
  0.8.0), and the key is now `(members_key, trait_efo_id, sex, drug)`. An azathioprine row and a
  mercaptopurine row for one TPMT × NUDT15 phenotype pair are two statements; the same drug twice is
  still a duplicate key.
- **A drug-scoped row outranks the same key without a drug, for that drug**, as a sex-scoped row does
  for its sex. A row scoped on both outranks either; a `male` row and an `azathioprine` row are
  incomparable where both apply, so a column they disagree on is withheld.
- **`meta_resolved.parquet` gains a `drug` column, and its grain is (row reached, sex, drug).** The scopes
  of one row are every combination of the sexes and drugs the rows reaching it state, `none` included on
  each axis, so a consumer taking, per axis, its own value where the target has rows for it and null
  otherwise finds at most one row, and none means nothing applies. A module stating no `drug` writes the
  same rows as before, with `drug` null. A combination's `replaces` holds within its own sex and drug
  scope.
- `meta.parquet` carries the authored cell, `reverse` writes it back, and the round trip is a fixed point.
- **`reference_examples/cpic_gene_pairs/` carries all three thiopurines**: 27 rows, CPIC's nine TPMT × NUDT15
  phenotype pairs for azathioprine, mercaptopurine and thioguanine, from the CPIC API call its README
  records (re-run 2026-11-04T17:15:31Z; the azathioprine texts were unchanged). Re-enriched and closed.

## 2026-11-04 — RM270: an indel's spelling-independent `vrs_id` reaches every variant parquet, and a filled coordinate is written left-aligned (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`weights.parquet` gains `vrs_id` (`List(Utf8)`, parallel to `alts`) and `vrs_spec`**; the three
  positional parquets (`pharm_variants`, `haplotypes`, `heteroplasmy`) gain the same pair as the
  comma-joined cell `resolution.csv` uses, and `studies.parquet`'s `proxy_loci` struct gains both fields.
  Both spellings of `rs72613567` (`4:87310240 T>TA`, `4:87310241 A>AA`) now carry one id on the parquet
  and `rs8176719`'s two placements carry two, so a consumer that mints VRS from its VCF has a join key
  that does not depend on the spelling. Each row's ids are copied from its own `resolution.csv` row by
  allele, never minted by the compiler (`compiler/vrs_columns.py`); an allele its key records with two
  ids is withheld.
- **`reverse` writes `vrs_id`/`vrs_spec` back** into `resolution.csv`, so `compile → reverse → compile`
  keeps every id and the second lap's `vrs_alleles_identified` (RM241's residual).
- Every module carrying `variants.csv` or a positional table gets a new `artifact.digest` on a 0.8
  recompile; `content_signature` does not move. INTEGRATION_0_8 § 1.19, COMPILER.md § *The VRS ids on
  the variant parquets*. Digest parity with the deprecated DuckDB path now holds when the table records
  no id; with ids, the two `weights.parquet` differ in those two columns only.
- **`enrich` writes a coordinate it fills from an rsID left-aligned**, ALT by ALT (`sequences.normalize_locus`,
  through the same `_left_align` RM267 compares with), so a caller's normalized VCF meets it on an exact
  join; a multi-allelic locus whose ALTs land on two references becomes two loci. An authored coordinate
  is judged and never rewritten: a warning names its leftmost spelling (`EnrichmentResult.spelling`). Every
  written row carries the verdict in a new `resolution.csv` column, `left_aligned` (tri-state, outside
  `resolution_signature`). A recorded row is respelled only under `--rederive`.
- **`reference_examples/shox_par1` re-derived**: `rs1569493663` is now `X:634689 CAG>C` and `X:634689
  C>CAG`, and `compiler/tests/test_consumer_join.py` passes with its RM270 pin removed — every row ClinVar
  carries joins.

## 2026-11-04 — PT2 §6: three meta-table reference examples compile, round-trip and state what they resolve (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`reference_examples/apoe_klvs_meta/`**: the legacy tag selector beaten by a locus row, APOE ε2 and ε4 as
  `allele_function.csv` items whose facts differ, the ε2/ε4 diplotype settling the confidence column and
  leaving the unstated `flags` withheld, KL-VS × ε4 as one combination that replaces the four rows it
  names, and APOE's study links on rs429358/rs7412 drawing no orphan warning.
- **`reference_examples/pleiotropy_tradeoff/`**: per-trait rows on bare locus members; `tradeoff` true on
  SH2B3, null on protective-only LPA, null with `meta_member_allele_ambiguous` on CETP rs5882 (on purpose).
- **`reference_examples/cpic_gene_pairs/`**: TPMT and NUDT15 drafted from the CPIC snapshot, and CPIC's nine
  azathioprine phenotype-pair recommendations as two-selector rows. Its README records three findings (the
  snapshot cannot reassemble a pair, `meta.csv` has no drug scope so one module holds one thiopurine, a pair
  row has no home for CPIC's `classification`) and one compiler defect it removed a `*1` row to avoid.
- `compiler/tests/test_reference_examples_meta.py` asserts each README's stated values off the compiled
  parquets, computed from the example's own CSVs.

## 2026-11-04 — PT2 §6: three reference examples carry the 0.8 study, HLA and model-organism shapes (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`reference_examples/longevity_studies/`**: five longevity loci and thirteen `studies.csv` rows from
  Timmers 2019 and 2020, Deelen 2019, Pilling 2017, a Research Square preprint (`pmid=NONE` + `doi`) and CHAMP.
  They use every 0.8 `StudyRow` column: `phenotype_class`, `sample_size`/`sample_unit`/`n_cases`, the age
  band, the stratum, `ancestry`, `effect_unit` and `proxy_rsid`. `artifact.digest` and `content_signature`
  survive the round trip; `resolution_signature` does not until RM331's fix lands, because reverse drops
  the proxy's `resolution.csv` row.
- **`reference_examples/hla_alleles/`**: three HLA alleles as `allele_function.csv` items, with `meta.csv`
  findings scoped by `sex` and one cited by DOI alone.
- **`reference_examples/model_organisms/`**: RM335's table beside a one-variant lead table, with one
  experiment in two sexes as two keys.
- Each README names what the build found in the sources and the shape. `docs/REFERENCE_EXAMPLES.md` §12–§14.

## 2026-11-04 — RM331: a study measured on an LD proxy gets r² with its proxy, in the study's own superpopulation (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`just-dna-enricher ld-pairs <spec>`** asks Ensembl REST's pairwise LD for r² and |D′| between each
  `studies.csv` row's `proxy_rsid` and its lead, in the 1000 Genomes phase 3 superpopulation the row's one
  `ancestry` code names, and writes a new derived table, `ld_pairs.csv`, keyed
  `(proxy_rsid, variant_key, ld_population)`. Online only; `--offline` asks and writes nothing.
- **Withheld is a status, never a zero.** Ensembl's `200 []` is `not_reported` (below its floor or not in LD),
  its `400` for an unknown id is `rsid_unknown`, a study naming several superpopulations or none gets its row
  as `ancestry_mixed` / `ancestry_unstated` with no population asked, and a coordinate-authored lead with no
  rsID is `lead_has_no_rsid`. Only `resolved` carries a number. A merged proxy's current id is kept in
  `answered_rsid`; the release (`ensembl_116`) is read in band.
- **Compiled and reversed**: `ld_pairs.parquet` joins `ARTIFACT_PARQUETS` after `consequences.parquet` (a
  module without the table keeps its digest), `manifest.ld_pairs` summarises it, `reverse` writes the CSV
  back. `VALID_SOURCE_LAYERS` gains `ld_pair`, and the `(ensembl, ld_pair)` licence row commits inside the
  table's write. No new warning code. INTEGRATION_0_8 § 1.2.4; the hand-run is `probes/LANES_0_8.md` § 6.
- **A proxy's resolved row now survives `compile → reverse → compile`.** It reached no parquet, so the
  reversed spec lost it, `resolution_signature` moved on lap 2 and the proxy allele check went silent.
  `studies.parquet` gains the compiler-filled `proxy_loci` (so every module with `studies.csv` gets a new
  `artifact.digest` on a 0.8 recompile; `content_signature` does not move), and reverse re-emits the rows.
  A test holds the tables the enricher resolves equal to the tables reverse rebuilds from; the proxy was
  the only gap.

## 2026-11-04 — RM267: an rsID two authorities place as two different events is withheld, and every written placement says who else was asked (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher, format** — `enrich` now compares every placement its links give an rsID with the two
offline witnesses this tier holds, the ClinVar snapshot and ClinVar-GKM (new `clinvar_gkm_cache=` /
`--clinvar-gkm-cache`, read locally, never downloaded by `enrich`). Two spellings are one event when
they are identical, when two substitutions trim to one spelling, when they mint one VRS id (exact, no
tolerance), or when they left-align to one spelling against the reference; otherwise the comparison is
undecided and counted. A placement two authorities give as two events is **withheld**: that locus gets
no row (an undisputed locus of the same rsID still does), an rsID left with none stays unresolved (so
`strict` refuses, naming the disagreement), a pair row keeps its authored coordinate, an
`overrides.csv` answer on the subject clears the unresolved state, and one warning names both
placements. Nothing is rewritten (PROPOSAL_0_8_PT2 §4 question 3). S117's
`rs8176719` (ABO O1) is the motivating case: the Ensembl snapshot's `9:133257520 G>GC` against the
`9:133257521 T>TC` dbSNP and Ensembl REST give, two haplotypes that mint two ids. Probed 2026-11-04 on real data: neither loaded witness holds `rs8176719` (ClinVar's 2026-06-27 VCF has no record at `9:133257510–529` and no `RS=8176719`; ClinVar-GKM lacks it, RM305), so against today's witnesses S117's own case is counted in the one-witness class and named in `detail`, not withheld. The spelling `9:133257521 T>TC` is dbSNP's and Ensembl REST's; the tests supply it as a ClinVar row to exercise the withhold.
`rs72613567` and `rs77944059` are respellings that mint one id and are written as before. A different
allele of the rsID is not a disagreement (`unplaced`), and a ClinVar fill has no independent witness
here. `resolution.csv` gains two optional provenance columns outside `resolution_signature`,
`placement_witness` (who was asked) and `placement_verdict` (`VALID_PLACEMENT_VERDICTS`: `same_event`,
`undecided`, `unplaced`; `same_event` only when every ALT was placed the same), and each witness a
written row names gets its `SourceRow` at the `resolution` layer, which the compiler's orphan check
now counts as used. The comparison attests as the new check `placement_agreement` (witness
`clinvar+clinvar_gkm`, with an `undecided` count and the one-witness count in `detail`);
`EnrichmentResult.placement` carries it. **A 0.7 compiler refuses a 0.8-enriched `resolution.csv`**
(`extra="forbid"`): upgrade first. A table written before 0.8 is compared only under `--rederive` or
after deleting it, and under `--rederive` a disputed subject's recorded placement is not carried
forward. No parquet and no warning code. INTEGRATION_0_8 § 1.18.

## 2026-11-04 — RM28: a study on a `pharm_variants.csv` variant is not an orphan, and a module with no `variants.csv` is checked (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`pharm_variants.csv` is an arm of the study-orphan check of its own** (the lead's decision,
  reversible until the cut). A study on a `pharm_variants.csv` row's variant is carried whether or not
  a `meta.csv` member reaches it; before, only a member's reach counted.
- **The check no longer waits for a `variants.csv`.** A diplotype-only or PGx-only module's
  `studies.csv` is checked against the arms it has, so a study on a variant in no table now draws
  `study_variant_orphan`, and `duplicate_study_citation`, computed in the same pass, runs there too
  (`@roster-is-as-wide-as-the-tables-it-reads`). Measured on the 16 `reference_examples/`: none gains or
  loses a warning.
- The message keeps its pinned prefix and its tail now names the new arm: ` — nor among haplotypes.csv's
  defining variants, pharm_variants.csv's rows or the rows a meta.csv member reaches.`
  ([INTEGRATION_0_8 § 1.15](history/INTEGRATION_0_8.md#115-which-study-rows-study_variant_orphan-reports-rm28-no-new-code)).

## 2026-11-04 — RM359: under `--strict` an escalated finding is an error only, and the docs state no registry totals (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **One finding, one channel.** A `compile --strict` used to publish every mode-ladder finding twice: once
  in `errors`, and once in `warnings` as the best-effort sentence its pre-flight had run into. It is now in
  `errors` only. `compile_module` runs its pre-flight (`validate_spec`) in its own mode, so a strict
  compile refuses with `validate --strict`'s accumulated errors where it used to stop at the first ladder
  that refused, and a resolution ladder publishes its longer refusal instead of its warning
  (`ResolutionOutcome.channels(strict=)`). `best_effort` output is unchanged. No new warning code.
  Asserted over every ladder code by `compiler/tests/test_one_channel_under_strict.py`; consumer note in
  [INTEGRATION_0_8.md](history/INTEGRATION_0_8.md) § 1.17.
- **No counts in prose beside a generated roster.** SCHEMAS.md said `authoring_reference()["vocabularies"]`
  had "21 entries today" (47 now). That number and the other registry totals the maintained references
  stated with nothing re-deriving them are gone; the paragraph states the rule that generates the list.
  The list is in [ROADMAP_HISTORY.md](ROADMAP_HISTORY.md) under RM359.

## 2026-11-04 — RM354: `gwas` reads the GWAS Catalog's REST API v2, and every client names a retired endpoint (patch, on `main`)

**enricher** — The GWAS Catalog retired the legacy REST API the `gwas` pass read; every legacy path now
answers HTTP 410, so `gwas_effects.csv` could not be filled for any module. The pass now reads
`/gwas/rest/api/v2/associations?rs_id=`, follows its paging, and takes `pmid`, study accession, trait and
EFO id from the association itself; ancestry is one request per distinct study
(`/studies/<accession>/ancestries`). Measured on `hfe_hemochromatosis`: 190 requests where the legacy API
took 382. Same `GwasEffectRow` columns, and the association ids carried over, so a re-run merges into a
table the legacy pass wrote. What changed in the values: `standard_error` is always empty (v2 publishes
none); `p_value` is the Catalog's mantissa/exponent pair (`3e-493` where the legacy pass wrote `0.0`);
an all-`NR` ancestry is empty rather than `NR`; an effect string outside v2's
`<number> [<unit>] <increase|decrease>` is withheld and counted in the new `GwasResult.unparsed_effects`,
which `--strict` refuses on and the CLI summary prints. The effect allele is taken from the
`snp_effect_allele` entry naming the queried rsID, never the first of a multi-SNP list. The client now
retries a 5xx and a 429 as well as a transport failure. `--no-study-facts` now skips only the ancestry request; pmid, accession and
trait are filled either way. A 404 on the association search is now could-not-ask (v2 answers a variant
it holds nothing for with an empty 200), so `gwas` left the 404-is-an-answer set.

Across the tier: a 410 Gone raises each client's own `*Retired`, a subclass of its could-not-ask type,
so existing handlers still catch it: `GwasRetired`, `GnomadRetired`, `EutilsRetired`, `CpicRetired`,
`PharmVarRetired`, `ReleaseRetired`, `LiteratureRetired`, `IdentifierRetired`, `PgsCatalogRetired`,
`LitvarRetired`, `CivicApiRetired`. The message carries the URL and the source's own text. `gnomad`,
`eutils`, `cpic`, `pharmvar` and the ClinVar release probe no longer retry a 400, 404 or 410; they retry
transport failures, 5xx and 429 (`net.retry_if_transient`). What a 404 means for each client is
unchanged and is tabled in ENRICHER.md § Exception contract. No format or compiler change and no identity
moves. One text-only change in format: the `GwasEffectRow` column descriptions name v2's fields.

## 2026-11-04 — RM355: `upload --dry-run` reports a refusal as the real run does, and the publisher reads its manifest once (patch, on `main`)

**enricher** — `just-dna-enricher upload --dry-run` on a module the publisher refuses (an attested file
missing, a declared file edited after the compile, no annotation table) now prints the same
`UPLOAD FAILED: …` line as the real run and exits 1, where it used to end in a traceback. The dry run still
contacts nothing, so a versioned-path collision is reported by the real run only. The plan and the publish
read `manifest.json` once (the version used to come from a second read), and an `artifact.files` entry whose
`name` is `""` is refused with the entry quoted, where the refusal used to read `attests ['']` and suggest the
file was missing. No format or compiler change, and no identity moves.

## 2026-11-04 — RM357: the authored tables that are not table kinds have one registry and one loader, and a refused `meta.csv` no longer reports its citations as uncited (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **One registry.** `just_dna_compiler.compiler.AUTHORED_NON_KIND_TABLES` registers `overrides.csv`,
  `meta.csv` and `model_organisms.csv` (CSV name, parquets, row model, its own table checks). Every list that named them is derived from it, among them `_INPUT_FILES`,
  `ARTIFACT_PARQUETS`, `_TABLE_DUPE_KEYS`, `_CITING_TABLE_KINDS`, `draft.DRAFTABLE`, `reverse_module` and
  the enricher's gene scope; COMPILER.md § The authored tables that are not table kinds has the full list.
- **One loader**, `load_authored_table(spec_dir, csv_name)`, for all three. `load_overlay` stays and is that
  loader on `overrides.csv`; `compiler.meta.load_meta` and `compiler.model_organisms` (both new in 0.8) are
  gone.
- **A refused table keeps its rows for the citing view.** A `meta.csv` with a duplicate key used to drop
  every row, so a `literature.csv` row only it cited was also reported as uncited, pointing the author at
  the wrong file. Now the duplicate is the one finding. A `meta.csv` or `model_organisms.csv` with a row
  that will not parse keeps the rows that did, so only the malformed row's own citation can still read as
  uncited; a malformed `overrides.csv` is still applied not at all.
- On a module with none of those refusals nothing moves: the 16 reference examples and the meta,
  model-organism and overlay fixtures give the same warnings, errors, digests and `artifact.files` listing
  as before.

## 2026-11-04 — RM356: two genes' `*2` defined by one variant are two `haplotypes.csv` rows (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`haplotypes.csv`'s duplicate rule reads `gene`, when both rows state it.** The key stays
  `(haplotype_name, variant_key, allele)`; `HaplotypeRow._KEY_DISTINCT_WHEN_STATED = ("gene",)` declares
  that two rows under it are two rows when both state a gene and the genes differ (case- and
  space-insensitive). The UGT1A genes share exons 2-5, so UGT1A1's and UGT1A6's `*2` can share a defining
  variant and allele, and the second was refused. An unstated gene is unknown, so a gene-less row still
  collides with any row under its key (`@absent-is-not-different`), and every refusal keeps its text.
- **One predicate at every "same row" site:** `compiler.tables.same_row`, asked by the compile/validate
  refusal, `draft.append_rows` (so a second gene's drafted row is `added`, never refused at compile) and the
  hints lint. RM351's `_gene_key` moved beside it so the two compare a gene one way.
- **`hints.TableKey.distinct_when_stated`** publishes the column beside `columns` (`describe_table` too).
- **`haplotypes.parquet` may now carry two rows sharing `(haplotype_name, variant_key, allele)`**, differing by
  `gene`; a reader indexing the table on those three adds `gene` (INTEGRATION_0_8 § 1.16).
- Additive: it only narrows what is refused. The reference examples carrying `haplotypes.csv` compile to the
  same `artifact.digest` and `content_signature` with and without the declaration. Tests:
  `compiler/tests/test_haplotype_key_gene.py`; one scenario in `features/compiler/licensing_closure_pgx.feature`.
- The class survey found no second instance: `AlleleFunctionRow` and `DiplotypeRow` key on `gene`, the CPIC
  drafter matches `(gene, allele)`, and RM351 had already re-keyed the cross-table checks.

## 2026-11-04 — RM28: a study on a variant `haplotypes.csv` defines, or a `meta.csv` member reaches, is not an orphan (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **`study_variant_orphan` counts what the module carries, not `variants.csv` alone** (PROPOSAL_0_8_PT2 §5 B1
  step 4). A study's variant is carried when it is a `variants.csv` row's, a defining variant in
  `haplotypes.csv`, or the variant of a `variants.csv` / `pharm_variants.csv` row a `meta.csv` member
  reached. The meta arm reads the rows `build_meta` already expanded each member to
  (`compiler/meta.py` `member_variant_rows`), so a selector covers exactly the rows it matched.
- **The case it was for:** APOE scored only as diplotypes (longevitymap v2's R-APOE-1). Its 14 study links on
  rs429358 and rs7412, the SNPs that define the ε alleles, drew the warning because neither is a
  `variants.csv` row. They no longer do, and a study on a variant in no table still warns.
- The warning fires less often, never more, and keeps its pinned prefix; the sentence gains a tail naming
  the wider search (INTEGRATION_0_8 § 1.15). The check still runs only in a module with a `variants.csv`.
- That closes RM28's 0.8 part. Its predicate half (open-world negation, OR, *trans* phase) stays parked in
  ROADMAP_0_8, out of bounds by the maintainer's 2026-11-04 decision.

## 2026-11-04 — RM353: the module publisher sends and guards exactly what the manifest declares (patch, on `main`)

**enricher** — `upload_module` (and `just-dna-enricher upload`) now sends `manifest.json` plus every file
the manifest declares in the module directory: the parquets `artifact.files` attests, the logo, the
readme, `provenance.json` (named in `manifest.provenance` and never uploaded until now) and every log. A
file on disk that the manifest does not declare is no longer sent, so a parquet left by an earlier compile,
or a logo the manifest does not name, stays behind. A declared name that leaves the module directory is
skipped with a warning, as RM347 did for logs. A declared file whose bytes no longer match the sha256
the manifest states (edited after the compile) refuses the publish and asks for a recompile. When the
manifest is absent, unparseable or has no `artifact.files` list, the publisher falls back to its old
allowlist, as before. The guard on `data/<name>/v<version>/` now compares every declared file's sha256 as well as `artifact.digest`, so
republishing a version whose logs, provenance, logo or readme changed is refused without `--force`; the
`PublishCollisionError` message names the files that differ. Every name passed to the hub is now
glob-escaped by one helper: the snapshot publisher's file list (a `data/chr[1].parquet` selected
`data/chr1.parquet` instead), a declared retirement's deletion, and `cache prune`'s deletion. No format or
compiler change, and no identity moves.

## 2026-11-04 — RM333, RM239, RM236: the Open Targets lane fills a locus-to-gene table, its colocalisations, per-transcript consequences and a fine-mapping posterior (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

- **A new snapshot lane, `opentargets`.** `just-dna-enricher opentargets build` mirrors Open Targets Platform
  release 26.09 from EBI's FTP over https (retried, translated to `OpenTargetsUnavailable`) and flattens five
  datasets into the lane snapshot; `--source` builds from parts already on disk, `--parts N` a test-sized one,
  and `release.json` records parts read against parts total. `cache status` shows it with its release label.
  The hand-run build is `probes/LANES_0_8.md` § 5.
- **`opentargets enrich <spec>`** reads the snapshot only (it never fetches) and the module's `resolution.csv`,
  and writes three new derived tables, each with its `(opentargets, <layer>)` licence row inside its own commit:
  `locus_to_gene.csv` (one row per study locus, gene and module variant, for every set the variant is a
  member of, led or not: the L2G score), `colocalisations.csv` (that study locus against a molecular-QTL
  study locus: `h4`, `clpp`, the right side's gene and tissue) and `consequences.csv` (one row per variant
  and transcript: SO accessions and `impact`). Several study loci per variant are kept, never collapsed.
  Members, not lead-only, so HFE C282Y, which sits in 82 GWAS sets and leads none, gets their rows.
  In `overrides.csv` a correction to either table keys on the pair and reaches every member's row; an
  `update` of `variant_key` is refused as re-keying, an `insert` matches on the `variant_key` it supplies, and
  a `suppress` removes every member's row. Two module keys naming one release allele have these rows withheld
  and are named in the pass's `shared_allele_keys`.
- **A `resolution.csv` row that states an rsID and no ALT now gets rows** (added 2026-11-04, build/RM333-noalt).
  It was skipped silently, so `apoe_epsilon`'s rs429358 and rs7412 had no L2G, coloc or consequence row. The
  pass reads every allele the release holds at the row's position: one allele carrying the rsID (or its
  `rsid_current`) on the row's REF, beside no other candidate, supplies the ALT for all four tables, and the key is named in
  `allele_supplied`; several candidates are withheld and named in `allele_unstated_withheld`, never one
  picked. An allele with an empty `rsIds` counts as a candidate, since the release leaves some alleles
  unlabelled: at `6:26091590 G` it names rs773443949 on `G>T` only, while ClinVar puts it on `G>A` too. A row
  with neither ALT nor rsID is withheld (`allele_unstated_no_rsid`). The supplied ALT is never written back
  to `resolution.csv`, and no derived row says which ALT it used. The snapshot's `variants.parquet` gains
  `rs_ids` for this, so **a snapshot built earlier must be rebuilt**: against one, those rows are
  `allele_unstated_unasked` and `--strict` refuses.
- **`gwas_effects.csv` gains `posterior_probability` and `fine_mapping_method` (RM239)**, filled by the same
  pass when exactly one fine-mapping value answers for a row's variant and study, and left empty and counted
  when the study has no credible set, the variant is not in it, or several sets disagree. No credible-set
  level: the release publishes the 95% set only.
- Each table compiles to its own parquet with a manifest block (`locus_to_gene`, `colocalisations`,
  `consequences`), is overlay-correctable through `overrides.csv`, and survives `reverse`. No causal or
  effector confidence label is computed (RM323's cut). No new warning code. INTEGRATION_0_8 § 1.2.3.

## 2026-11-04 — RM305: ClinVar-GKM's indels are a lane, an offline witness for where an indel sits (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher** — A new cache lane, `clinvar_gkm`: ClinGen's ClinVar-GKM Parquet set cut to its
GRCh38 net insertions and net deletions (309,405 alleles on the 2026-10-24 set), each with its VRS id,
SPDI, gnomAD-style VCF spelling, ClinVar variation and rsID. It is a **witness**, not a check: it runs
nothing of its own, and RM292's records and RM267's comparison name it as what they checked against.
`clinvar-gkm build` downloads `allele.parquet` and `variation.parquet` whole (the source asks for whole
downloads, not range reads) and refuses any file whose size or sha256 differs from the set's
`manifest.json`, the new `ClinVarGkmMismatch`: the source overwrites its one Parquet set weekly, so
the pin is `(source_release, sha256)`, and a release landing mid-build is named as such.
`release.json` records `dataset` `clinvar_gkm_<source_release>`, both digests, the line's newest weekly
release, and `vrs_version` 2.1.1 with its basis (declared by the source's changelog; the bytes state no
version). `ClinVarGkmWitness.lookup` takes a VRS id, an rsID or a one-ALT `chrom:start:ref:alt` key and
returns every placement, never a pick; `ids_comparable` says a VRS-id comparison is sound only at the
same VRS minor, so against today's 2.0 minter the VCF spelling is the key. `clinvar-gkm currency` and
`lane_currency` answer three questions apart: a newer Parquet set exists, the set was overwritten
under the same release, or the set itself lags the newest weekly release (which a rebuild cannot fix).
`clinvar_gkm` joins `currency.default_probes`, so `--verify-datasets` asks it for any module whose
`sources.csv` names it, and `CLINVAR_GKM_TERMS` (CC0 over ClinGen's transformation, ClinVar's
attribution and disclaimer verbatim) joins `TERMS_BY_SOURCE` under its own name. CC0 permits
publishing, so the lane has `ensure_clinvar_gkm_snapshot` and a `just-dna-seq/clinvar_gkm` repo (not
created yet), reached through `cache rebuild --only clinvar_gkm --publish`. No warning code, no model
or parquet change.

## 2026-11-04 — RM326, RM328: `weights.parquet` says whether a locus's evidence is European-only, and which outcomes were studied (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — `weights.parquet` gains four derived columns, repeated on each genotype row of a
locus and read off its supporting study rows (same rsid or same `chrom:start:ref`). `eur_only_evidence`
is true when every row states only `EUR`, false when one states another code, and null when any states
none or there are none. The outcome strip `outcome_healthspan`, `outcome_lifespan`,
`outcome_exceptional` is true when a row's `phenotype_class` maps to the cell
(`vocab.OUTCOME_STRIP_CELLS`: `HEALTHSPAN`; `PARENTAL_LIFESPAN` and `OWN_SURVIVAL`;
`EXTREME_SURVIVAL_CC` and `FAMILIAL`) and null otherwise, never false. None is authored and `reverse`
writes none back. Closes RM326 and RM328.

## 2026-11-04 — RM326, RM329, RM330: one paper's several outcomes, bands and strata are not duplicate citations (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**compiler** — `duplicate_study_citation` reads the 0.8 study columns by RM140's rule: two rows for one
`(variant_key, pmid)` are two claims when `phenotype_class`, an age-band cell (`age_min`, `age_max`,
`age_of`, each on its own) or the stratum pair is stated on both and differs, as `statistical_test`
already did. An unstated cell is unknown and the pair still warns; `proxy_rsid` is not read. Every case
that still warns keeps the byte-identical message, and a module writing none of the new columns warns
exactly as before. Closes RM329 and RM330 (both halves of RM330 are now on 0.8).

## 2026-11-04 — RM332: an effect states its unit on the study row, and `weights.parquet` carries it when the studies agree (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — `studies.csv` gains `effect_unit`, free text and verbatim, the column
`gwas_effects.csv` has carried since 0.6. `weights.parquet` gains a derived `effect_unit` per variant:
the unit every supporting study row that states one agrees on, null when none states one or two
disagree. It is not authored on `variants.csv` (the maintainer cut that half) and `reverse` never writes
it back. Every module carrying `variants.csv` gets a new `artifact.digest` on a 0.8 recompile, since
`weights.parquet` gains a column; `content_signature` does not move.

## 2026-11-04 — RM331 (the author's half): a study measured on an LD proxy says so, and its allele is checked against the proxy (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler, enricher** — `studies.csv` gains `proxy_rsid`, the variant a study measured when it
stood in for the row's lead. A proxy on a row naming no variant, or equal to its own `rsid`, is refused.
`study_effect_allele_not_at_locus` checks `effect_allele` against the proxy's resolved alleles when one is
stated, never the lead's, and names both in its text; a proxy with no `resolution.csv` row withholds.
`enrich` resolves each stated proxy as a subject (after every table naming a module variant), so the
row exists. A proxy is not one of the module's loci, so the GWAS, frequency and clinical-assertion passes
leave proxy-only rows out (naming them runs the subject collector, so the frequency and
clinical-assertion passes now refuse an invalid PGx or heteroplasmy table, as `enrich` already did). An
invalid study row does not stop `enrich`: the valid rows' proxies are
asked for and one warning names the rest. The r² between proxy and lead, computed in the study's
`ancestry`, is still to come on 0.8.

## 2026-11-04 — RM330: a study row states the stratum its estimate was measured in (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — `studies.csv` gains `stratum` and `stratum_level`, free text and written both or
neither (`sex`/`male`, `parent_sex`/`father`); one without the other is refused. They reach
`studies.parquet` and `reverse` writes them back. This is RM330's study half; its conclusion half,
`meta.csv`'s `sex`, shipped with the meta-table.

## 2026-11-04 — RM329: a study row states the age band its estimate covers, and whose age it is (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — `studies.csv` gains `age_min` and `age_max` (years, finite and non-negative;
either may be empty for an open band) and `age_of` (closed: `participant`, `parent`). No refusal ties
the three together. They reach `studies.parquet` and `reverse` writes them back. `age_event` was cut by
the maintainer before the build.

## 2026-11-04 — RM328: a study row names the ancestry it was measured in (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — `studies.csv` gains `ancestry`, optional, multi-valued and closed over the 1000
Genomes superpopulation codes (`vocab.VALID_SUPERPOPULATIONS`: `AFR`, `AMR`, `EAS`, `EUR`, `SAS`). A
trans-ethnic study lists its codes; `population` stays free text. `pgs.VALID_TRAINING_ANCESTRY` is now
derived from the same constant plus `multi`, so the five codes are one vocabulary; its members are
unchanged. The column reaches `studies.parquet` as a list and `reverse` writes it back `|`-joined.

## 2026-11-04 — RM326: a study row states which outcome it measured (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — `studies.csv` gains `phenotype_class`, optional and open, with longevitymap v2's
twelve classes as the recommended members (`RECOMMENDED_PHENOTYPE_CLASSES`: `EXTREME_SURVIVAL_CC`,
`PARENTAL_LIFESPAN`, `OWN_SURVIVAL`, `VIABILITY_AF`, `HEALTHSPAN`, `MULTIVARIATE_AGEING`, `FAMILIAL`,
`DISEASE_DEPLETION`, `RARE_BURDEN`, `EVOLUTIONARY`, `MR`, `BIOMARKER`). A token outside them is kept and
draws the new warning `phenotype_class_unrecognized`, once per module, naming each token with its row
count, in both modes. It reaches `studies.parquet` and `reverse` writes it back. **New warning code:** a
reader pinned to 0.7 refuses a manifest carrying it (INTEGRATION_0_8 § 1).

## 2026-11-04 — RM325: a study row states how many were analysed, in what unit, and how many were cases (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — `studies.csv` gains `sample_size` (the total analysed, cases included),
`sample_unit` (closed: `individuals`, `lives`) and `n_cases`, optional and declared after every 0.7
column. A `sample_size` without its unit is refused, since a parental-lifespan study counts two lives
per participant, and so is an `n_cases` larger than the `sample_size` beside it. The three reach
`studies.parquet` (the counts as `Int64`) and `reverse` writes them back. A module that leaves them out
keeps its `content_signature`; every module with `studies.csv` gets a new `artifact.digest` on a 0.8
recompile, because the parquet gains columns.

## 2026-11-04 — RM349: a `pmid=NONE` row's DOI is checked to exist, and its quote matched where the text is reachable (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher** — The literature pass now asks about a work cited by DOI alone. Each distinct DOI on a
`pmid=NONE` row (`spec.doi_key`) is put to Crossref, and the answer names the title Crossref holds for
it, in the `citation_existence` detail and on the CLI (`NONE doi <doi>: names '…'`). A DOI no
registration agency knows is a finding, joins `doi_missing`, and is refused under `--strict`. Its quotes
are matched against the text Europe PMC holds for that DOI: a record with a PMC id goes through the
Europe PMC and BioC rungs, and a bioRxiv/medRxiv preprint goes through Europe PMC's preprint repository,
which serves the JATS the documented `fullTextXML` route answers 500 for. The abstract is the fallback
(a hit settles a quote, a miss does not), and `fulltext_status` keeps its meaning: `retrieved`, `absent`
or `unreachable`. Settled quotes join the `provenance_quote` denominator. A module citing only by DOI
records `citation_existence` with `source="crossref"`, or skips it as `not_requested` (`--no-doi`) or
`unreachable`; offline both records say `offline` (the quote record used to say `unsupported`). Nothing
is written to `literature.csv`, whose rows stay keyed on a PubMed id, so every online run asks again.
`LiteratureResult.doi_citations` holds one `DoiCitation` per DOI.

**A Crossref 404 is no longer read as "this DOI does not exist" by itself.** `/works` answers 404 for
every DOI another agency registered, such as a DataCite dataset (`10.5281/zenodo.3360392`), which is
real. After a 404 `CrossrefClient.work` asks `/works/{doi}/agency`: another agency answers
`exists=True` with `CrossrefWork.agency` set and no title, a 404 there is `False`, and anything else
withholds. This also changes an authored DOI's check on a PubMed row and `hint citation --doi`. A
`literature.csv` row pinned before this with `doi_exists=false` for such a DOI keeps its verdict, since a
pinned row is not re-fetched: delete the sidecar to re-derive it.

**format** — `literature.settled_quotes`, the rule `LiteratureRow.quotes_checked` applies, as a function
for a citation that has no row.

## 2026-11-04 — RM292: every verification check names its witness, and a check that reads its own source says so (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

A record in `verification.json` (and `manifest.verification.checks[]`) now states what the check read
and what it read it against. `VerificationRecord` gains `checked_source`, `witness_source`, `undecided`
and `independence` (all optional, `since 0.8.0`); `independence` is derived from the two sources over the
new closed `VALID_VERIFICATION_INDEPENDENCE` — `self_consistent` when they are one source, `independent`
when they differ, `null` when either is unknown. The enricher's roster
`just_dna_enricher.verification.CHECK_WITNESSES` declares both sides for every emitting check, and
`ran()`/`skipped()` fill every record from it, so a check with no entry cannot be recorded; an equality
test over the roster and the vocabulary keeps it whole, and ENRICHER.md's check table gains `Reads` and
`Against` columns asserted equal to it. `record_verification` settles `authored` against the module's
licence table: a ClinVar-drafted, unedited `clin_sig` column now reads `clinvar` against `clinvar`, and a
licence row naming the witness with no digest withholds the side. `rsid_coordinate_agreement` publishes
the indel pairs its RM31 tolerance abstains on as `undecided` (`@tautology-zero`). **An old-reader
break:** a 0.7 reader refuses a 0.8-written record (`extra="forbid"`, 0.7's `producer` shape again) —
[INTEGRATION_0_8 § 1.13](history/INTEGRATION_0_8.md). No published `verification.signature` moved.

## 2026-11-04 — RM335: model-organism evidence has a table of its own, `model_organisms.csv` (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format** — `just_dna_format.model_organisms.ModelOrganismRow`: one row per model-organism lifespan
finding about a human gene. `gene` (required, the human symbol), `orthologue`, `species`, `model_type`,
`sex` (the animals', free text; not `meta.csv`'s karyotype condition), `diet`, `lifespan_effect`,
`concordance` (closed: `concordant`, `discordant`, `nonmonotone`; empty is unstated), `pmid`, `doi`. It
inherits `CitationPair`; the citation is optional and an uncited row draws no warning. The key is every
column but `lifespan_effect` and `concordance`.

**compiler** — The table is authored input (in `manifest.inputs` and `content_signature`), keyed (a
duplicate is refused), a citation site (`_CITING_TABLE_KINDS`), and compiles verbatim to
`model_organisms.parquet`, appended last to `ARTIFACT_PARQUETS`; `reverse` writes it back and the round
trip is a fixed point. It is registered beside the meta-table rather than as a `_TABLE_KINDS` entry, so it
is **not a lead table**: a module carrying only this file is refused as having no recognized table, and its
genes stay out of `manifest.stats.genes`. Annotation only: it reaches no weight, effect, tier or meta
member. `describe`/`template`/`stub` answer for it (`DRAFTABLE`), which also puts its `gene` in front of
`check-identifiers`. A module carrying no such file keeps its digest. INTEGRATION_0_8 § 1.2.2.

**enricher** — `gene_metrics.module_genes`, the scope of the constraint, gene-validity and ClinGen dosage
passes, leaves `model_organisms.csv` out (a gene named only there is not one of the module's genes, as
`manifest.stats.genes` already says); `authored_identifiers`/`authored_rows` gain a keyword-only
`exclude` for it. `check-identifiers` reads the table as it reads every authored one.

## 2026-11-04 — RM351: the PGx cross-table checks know an allele by its gene, and an HLA allele is no longer "undefined" (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — The two cross-table PGx checks key a named allele on `(gene, allele)`, not on
the bare name. `star_allele_undefined` used to let one gene's definition answer for another's: a module
defining CYP2C19 `*2` and using CYP2C9 `*2` with no definition got no warning, and now gets one. The
message keeps its wording and appends the gaps grouped per gene (*"By gene: CYP2C9 \*2; CYP2D6 \*36,
\*37."*); genes compare case-blind, so `Cyp2c19` and `CYP2C19` are one gene. An allele of an HLA gene
(`pgx.is_hla_gene`, the `HLA-` prefix RM334's grammar reads) that `haplotypes.csv` defines nothing for
is typed by name and defined by no variant, so it is no longer reported as one that "can never match";
an HLA gene the module does define by variants is checked like any other. When the warning fires for
another gene it names the HLA genes it did not check, and when the only undefined alleles are HLA
alleles, nothing fires. In `diplotype_definitions_identical` and `diplotype_phase_ambiguous`, one gene's `*2` no
longer merges its defining variants into another gene's `*2`, which had silenced a real finding. A
`haplotypes.csv` row with no `gene` still defines its name for every gene, as before, so a module
that leaves `gene` out of `haplotypes.csv` is warned about the same alleles as before; only the
appended text is new. The six PGx reference examples report the same gaps as before.
No column, code or identity changes.

## 2026-11-04 — RM327: `meta_resolved.parquet` says which rows carry a trade-off, computed from the per-trait meta rows (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**compiler** — `meta_resolved.parquet` gains `tradeoff`, a nullable boolean between the fact columns and
`withheld`. It is computed per allele-bearing member: `true` when one member has a `protective` per-trait
row on one trait and a `risk` per-trait row on another (each a one-member `meta.csv` row with
`trait_efo_id` and `direction`), and it lands on every row that member reaches, a diplotype reached
through an `allele_function` allele included. Two members are never pooled, so two alleles meeting at a
heterozygous diplotype are not a trade-off. A `mediator` row counts; `neutral`, `unknown`, `contested`
and a direction the compile withheld do not. On one trait at one row the fact columns' precedence runs
first, so a narrower judgement on that trait (a sex-scoped row, a diplotype over the allele it contains, a
genotype over its locus) drops the broader one there. **It is `true` or null, never `false`**: RM327's false arm needs every trait's judgement stated,
and a module states no closed list of traits.

**format** — `tradeoff` leaves `vocab.RESERVED_NAMES_0_4` (three names now) and joins
`vocab.MISPLACED_COLUMN_REASONS`, since it is real on a generated table and still never authored. A
`tradeoff` column on any authored table is refused, as before, with a reason that now says the compiler
computes it. `authoring_reference()` gains `misplaced_columns`, that map, beside `reserved_names`.

**What changes for you.** A module with per-trait meta rows recompiles with one more column on
`meta_resolved.parquet`, so its `artifact.digest` moves and its `content_signature` does not. A module
without `meta.csv` is untouched. A tool listing unwritable names from `RESERVED_NAMES_0_4` alone no longer
sees `tradeoff`; read `MISPLACED_COLUMN_REASONS` too.

## 2026-11-04 — RM352: a release record can declare a toolchain-only byte move, backed by a fixed-compiler sweep (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — `VALID_RELEASE_CHANGE_KINDS` gains `toolchain`: the bytes moved, the content did
not, and the recorded toolchain (`compilation.toolchain`, RM342) says why. It is legal on
`parquet_bytes` only, and `RecompileAnswer.toolchain_moves` reads it beside `corrections` and
`additions`. The release gate accepts it only when a second sweep backs it, with this release's
compiler on both sides and only the toolchain varied (`sweep --toolchain-before DIR`). Both sides must
record different toolchains, the sweep must share the release's AFTER tree, and `content_signature`
must not move. A module's move counts as the toolchain's only where the previous compiler and this one
wrote the same bytes under the previous toolchain, so the cut builds its BEFORE tree under the previous
polars too. When `toolchain` is the axis's only kind every moved module must pass that test. Each
condition has its own `TOOLCHAIN_*` finding phrase. `SweepMeasurement` records each side's toolchain
and digests (`before_toolchain` / `after_toolchain`, `before_digests` / `after_digests`). Measured on this branch: the sixteen reference examples
compiled by one compiler under polars 1.44.2 and 2.1.0 move `parquet_bytes` on 16 of 16 and
`content_signature` on none. The Constitution's Goals sentence on integrity now names the recorded
toolchain beside the pinned compiler version. A 0.7 `just-dna-format` refuses a serialized record
carrying `kind: toolchain`; see [INTEGRATION_0_8.md](history/INTEGRATION_0_8.md) § 1.11.

## 2026-11-04 — RM347: the HuggingFace publisher uploads the logs a module's manifest names (patch, on `main`)

**enricher** — `upload_module` (and `just-dna-enricher upload`) now sends every path `manifest.logs`
names, so a published module's manifest no longer names logs the repository lacks. The list is read from
the manifest the directory carries, never from a glob, and `UploadPlan.files` lists the logs as paths
relative to the module (`logs/authoring.log`), so `--dry-run` shows them. A file under `logs/` that the
manifest does not name is not uploaded. A named path that is absolute, uses `..`, resolves outside the
module directory, is hidden and not a `*.log` (the compiler's own discovery rule), or is one
`upload_folder`'s default ignore list drops (`.git`, `.cache/huggingface`) is skipped with a warning, and
the publish goes on. `UploadPlan.files` entries were basenames until now; a caller that joins or compares them as
basenames should expect a `/` in a log's entry. An absent or unreadable manifest
behaves as before. The upload's allowlist is now the plan itself, glob-escaped, so the dry run is exactly
what is sent. No format or compiler change, and no identity moves.

## 2026-11-04 — RM348: `logs/` discovery stops trusting the filesystem (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**compiler** — Every path log discovery considers, the top-level `*.log` included, must resolve to
exactly where it lies inside the spec directory. A symlink at any level stays behind with
`log_file_not_shipped`'s symlink reason, now *"it is a symlink or lies under one, and a link can reach
outside the module"*, and a `logs/` that is itself a link is not walked: one finding names `logs`.
Every discovered file is held to one ceiling, `LOG_MAX_BYTES` (5 MiB, read from `stat` before any byte;
`LOG_IMAGE_MAX_BYTES`, RM338's name on `main`, stays as an alias of it), and the oversize reason now reads *"it is
larger than the ceiling for a file discovery ships"*. A file the compile cannot stat or open stays behind
with a new reason, *"the compile could not read it"*, where a `PermissionError` used to fail the
compile; a directory under `logs/`, or `logs/` itself, that the compile cannot list and search draws
the same reason in place of the files it hides, which the walk used to skip without a word. **This
narrows what a `*.log` did before RM338:** a symlinked `*.log`, one beside the spec or under `logs/`,
and a `*.log` over 5 MiB used to ship and now stay behind with a warning. A `*.log` is
still not checked for content. An explicit `log_files` list is unaffected, and neither identity moves.

## 2026-11-04 — RM28, RM323, RM324 (and RM327's rows, RM330's `sex`): the meta-table, `meta.csv` (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler, enricher** — A new optional authored table, `meta.csv` (`just_dna_format.meta.MetaRow`),
maps a member set to a finding and/or the per-locus facts. A member is `table[column=value, …]` over
`variants`, `diplotypes`, `pharm_variants` or `allele_function`, members joined by `&`; conditions are
AND-ed and `=` on a list column means contains. Columns: `members` (required), `trait_efo_id`,
`trait_role` (`mediator`), `direction`, `conclusion`, `negatives`, `tier`, `age_of_action`,
`age_of_action_confidence`, `flags`, `pmid`, `doi`, `sex` (`male`/`female`). The key is the sorted members,
the trait and `sex`, so `A & B` and `B & A` are one key. `module_spec.yaml` gains `tier_scale`, required
by any `tier` cell, copied into the manifest and written back by `reverse`. The compiler expands every
member and writes `meta.parquet` (the authored rows, verbatim selectors, their matches, `replaces`,
`withheld`) and `meta_resolved.parquet` (each row a one-member meta row reaches, with each fact after
precedence and the columns withheld where two incomparable rows disagree). New manifest field
`meta_selectors` (each member's match count); new warning codes `meta_selector_matches_nothing` and
`meta_member_allele_ambiguous`. `meta.csv` alone is not a module. The enricher's rsID currency pass asks
dbSNP about every rsID a member names. See [INTEGRATION_0_8.md](history/INTEGRATION_0_8.md) and
[COMPILER.md § The meta-table](COMPILER.md#the-meta-table-08--expansion-precedence-and-the-two-parquets).

## 2026-11-04 — RM303: the snapshot layout and `release.json`'s model move into `just-dna-format` (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, enricher** — New module `just_dna_format.snapshot`: the reference-snapshot layout names
(`data/`, the sidecar and root-filename tuples, `LICENSE.txt`, `release.json`, the two named payload files),
`SnapshotRelease`, the model of `release.json`, and `read_release` / `write_release` / `release_label` /
`release_is_unreadable` / `holds_snapshot_payload`. A Goals amendment records that the format package also
defines this layout. `just_dna_enricher.locations` imports the names, so imports from there keep working,
but **`read_release` now returns a `SnapshotRelease` or `None`, not a dict**. Every builder writes
`release.json` through `write_release`, and an AST walk refuses a hand-built one. Keys are written in
one spelling: `license` (CIViC wrote `licence`), `row_count` for a total and `row_counts` for a per-file
map (three builders wrote `rows` for one or the other); the old spellings of published snapshots are read
and never written. ClinVar's builder now writes `dataset`, and a ClinVar snapshot built before reads its
label from `clinvar_file_date` through the same formula, so `CacheLane.release_label`'s ClinVar override
is gone and `cache status` prints the same labels. See [INTEGRATION_0_8 § 1.9](history/INTEGRATION_0_8.md).

## 2026-11-04 — RM253: the CPIC drafter defines UGT1A1 `*28`, spells CPIC's DEL/INS/repeat notation, and drafts HGVS-named genes (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher** — `draft --gene UGT1A1` now defines `*28`, `*36` and `*37` (and `*80+*28`, `*80+*37`), so
`validate` no longer warns that they are used but not defined. CPIC's `DEL<bases>`, `INS<bases>` and
repeat-count `UNIT(n)` values are spelled as the VCF-anchored, left-normalized indel a caller writes,
reading the anchor and the run from the GRCh38 reference (`*28` is `2:233760233 C>CAT`, `*36` `CAT>C`,
`*37` `C>CATAT`; the reference count is written `C>C` there). A repeat row is keyed by its coordinate
and carries no rsID, since `rs3064744` is in no caller's ID column. RYR1's `DEL` + `INS` pair at one
locus is read as the delins it is. HGVS-named alleles are written with spaces dropped and `&` for the
comma (`c.1129-5923C>G&c.1236G>A(HapB3)`), so DPYD, RYR1, CACNA1S and MT-RNR1 draft; `--allele`
accepts either spelling and keeps `Reference` as it keeps `*1`. What still cannot be spelled is
reported by reason: a bare `DEL`, alternatives (`GAGTCG(3) OR GAGTCG(4)`), and a reference that
disagrees or could not be read (every notation row under `--offline`). `draft_gene` gains a
`sequences` argument; the CPIC client no longer reports notation rows as skipped. See
[ENRICHER.md § PharmVar and CPIC gotchas](ENRICHER.md#pharmvar-and-cpic-gotchas) and
[ROADMAP_HISTORY § RM253](ROADMAP_HISTORY.md#rm253--a-repeat-count-star-allele-ugt1a1-28--ta8-has-no-home-a-diplotype-can-name-and-the-cpic-drafter-translates-none-of-cpics-notation).

## 2026-11-04 — RM334: an HLA allele name is checked against IPD-IMGT/HLA's grammar (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, enricher** — An HLA allele is an `allele_function.csv` row (there is no HLA table). Where `gene` starts
with `HLA-`, `allele` must be `*`, then two to four colon-separated numeric fields of at least two
digits, then an optional expression suffix (`N`, `L`, `S`, `C`, `A`, `Q`): `*15:01`, `*57:01:01` and
`*02:01:01:02N` pass, and `15:01`, `*1501`, `*15:01X` and `*15` are refused by `validate` and `compile`
alike, with a message naming the shape. Every other gene keeps the permissive name rule. The
published-module scan found no HLA row in any reference example or in any of the 46 versions in the
registry's catalogue, so the refusal breaks no published module. Whether the allele exists in
IPD-IMGT/HLA's list is not checked; that lane is in 0.9. The CPIC drafter skips an HLA allele the
model refuses, with the same reason (`pgx.hla_allele_refusal`), instead of failing the draft.

## 2026-11-04 — RM322: a diplotype row states its trade-off and its report group (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler** — `diplotypes.csv` gains two optional free-text columns, `negatives` and
`category`, the `variants.csv` columns of the same names with the same descriptions. A scored diplotype
such as APOE ε, which v2 scores once as a pair, can now carry the trade-off and the report group a
variant row could. Both reach `diplotypes.parquet` and come back through `reverse`. `category` binds no
vocabulary, as on `VariantRow`. A stated cell moves `content_signature`; a module that leaves both out
keeps its signature, but its `artifact.digest` moves on a 0.8 recompile because the parquet has two more
columns. They are the last two columns, so no 0.7 column changes position. The maintainer cut `priority`, `actionability` and `flags` from the item.

## 2026-11-04 — RM336: a DOI in `pmid` is refused, and `pmid=NONE` cites a preprint by its `doi`, on every citing table (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler, enricher** — A `pmid` cell whose only identifier is a DOI is refused, naming the
DOI; before, `10.1101/2025.03.01.640000` parsed as six PubMed ids and the literature pass looked each
one up. `extract_pmids` skips a DOI's digits, so a PMID beside a DOI is kept. A work PubMed does not
index is cited as `pmid=NONE` (exactly), which makes `doi` mandatory and DOI-shaped. One rule,
`spec.CitationPair`, on every model with a `pmid` (`StudyRow`, the four binning kinds,
`PharmVariantRow`, `GwasEffectRow`), asserted by an equality over the model registry; the last three
gain an optional `doi` column (nullable in their parquets, so their `artifact.digest` moves on
recompile). Two `NONE` study rows on one variant are told apart by their DOI in the duplicate check,
and study findings name a `NONE` row by its DOI. A quote on a `NONE` row, which the literature pass
cannot match (it reads text by PubMed id), is counted and reported as `unsupported` rather than as no
quote, and a module citing only by DOI gets an `unsupported` existence record instead of a refusal.
Every published module (the prod registry, 24 modules, all 47 versions, and `reference_examples/`) was
scanned first: no `pmid` cell holds a DOI. A 0.7 reader refuses `NONE` and the new columns
([INTEGRATION_0_8 § 1.5](history/INTEGRATION_0_8.md)).

## 2026-11-04 — RM304: a `vrs_id` says which VRS minted it, and the module pins one (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler, enricher** — VRS 2.1 re-ids some ambiguous insertions, so an id now carries the
version that minted it and the manifest pins the version a module's ids are meant under.

- **The per-row version is `resolution.csv`'s `vrs_spec`**, which the enricher has written since 0.5 and
  nothing read. No new column: the item was filed believing nothing recorded a version, and a second
  column for the same axis would break P5. The enricher now reads the version off the library
  (`ga4gh.vrs.VRS_VERSION`, `"2.0.1"`) and stamps it at the spec's minor (`"2.0"`, as before) through
  `vrs.vrs_spec_release`. It stamps only rows it mints. A recorded id's cell is left alone, and empty
  means *unstated*.
- **The pin, `manifest.compilation.vrs_version`**, is the VRS minor the compiler verifies against
  (`"2.0"`), or `null` when no allele in `resolution.csv` carries an id.
- **New warning code `vrs_version_differs`**: a row whose `vrs_spec` names another version is reported
  beside each allele's own verdict. A substitution that recomputes differently is still the mismatch
  error within the pin's major, and is counted in this line only under another major, where the digest
  serialization differs. One line per stated version, a warning in both modes, actionable (re-mint).
  `vrs mint` and `enrich` report the same code for recorded ids under a version other than the minter's.
- `ga4gh.vrs` stays capped `<2.4`. The insertion `rs72613567` is pinned to
  `ga4gh:VA.Jml7SNku3QQBCVIj78BGiFvR21bNkos7` behind `JUST_DNA_NETWORK_TESTS=1`. No parquet carries the
  version yet; RM270 carries the minted id and its version onto the artifact.

## 2026-11-04 — RM342: the manifest records the toolchain that wrote the bytes, and a digest it explains says so (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format, compiler, enricher** — Every compile now stamps `manifest.compilation.toolchain`, the Python and
polars that wrote the bytes (`{"polars": "2.1.0", "python": "3.13.1"}`; a library added later is a new key).
It is optional and outside `artifact.digest`, like `compiler_version`, and `null` on older manifests. From
polars 2 every parquet footer names its polars release, so one compiler beside two polars mints two digests
for equal content. Where a fresh compile meets a recorded digest, that case now says so: `upload` raises
`ToolchainDiffersError` (a subclass of `PublishCollisionError`, still a refusal unless `--force`) and prints
`TOOLCHAIN DIFFERS`, and the release sweep reports `bytes_reason: "toolchain_differs"` per module. If either
manifest records no toolchain, or both record the same one, the old outcome stands. Principle 4 is amended:
reproducibility is pinned via `compiler_version`, the recorded toolchain and the resolved reference.
`verify_manifest` is unchanged. See [INTEGRATION_0_8.md](history/INTEGRATION_0_8.md).

## 2026-11-04 — RM337: a coded warning names each file under `logs/` that does not ship (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format** — `VALID_WARNING_CODES` gains `log_file_not_shipped` (actionable). An older reader refuses a
manifest that carries it ([INTEGRATION_0_8 § 1](history/INTEGRATION_0_8.md)).

**compiler** — Every path under `logs/` that discovery leaves behind now draws one warning, in both
modes and never a refusal: `<path> does not ship with the module: <reason>.` The reason is one of the fixed sentences
in `LOG_NOT_SHIPPED_REASONS`: a hidden path; a symlink, including one to a directory or to nothing; an
image over `LOG_IMAGE_MAX_BYTES`, with both sizes; an image whose first bytes are not its format's
signature; an SVG, which can carry script; any other extension; text that is not UTF-8, with the
offset of the first bad byte; a `.json` that does not parse; and a `.jsonl` line that does not parse,
with the first such line's number. `_log_content_agrees` became `_log_left_behind_reason`, which returns
the reason or `None` and so decides and explains in one place, and `_collect_logs` returns its warnings
beside the entries. The warnings reach `CompilationResult.warnings`,
`manifest.compilation.warnings_summary` and the `compile` output. One line per file, with no cap. An
explicit `log_files` list draws none, and the top level is unchanged. What ships, and both identities,
are as RM338 left them. Before this, the registry's server-side compile dropped such a file without a
word to the uploader (S125).

## 2026-11-04 — RM338: `logs/` ships checked text and images, not only `*.log` (patch, on `main`)

**compiler** — Under a module's `logs/`, discovery now ships `.txt`, `.md`, `.json` and `.jsonl` when the
content agrees with the name (UTF-8 text; `.json` parses; every non-blank `.jsonl` line parses), and
`.png`/`.jpg`/`.jpeg` when the file starts with its format's magic and is at most 5 MiB
(`LOG_IMAGE_MAX_BYTES`). SVG never ships, and neither does a hidden path or a symlink of the new kinds.
`*.log` ships unchecked, as before, and the top level is unchanged. Each newly shipped file is listed in
`manifest.logs` like any log and named by an info line on `just_dna_compiler.compiler`, and by a
`log ships: <name>` line in `just-dna-compiler compile`, so an author sees it before publishing. A file
that fails its check stays
behind as before, with no warning: that warning is RM337, a minor. An explicit `log_files` list is
unaffected. Neither identity moves, since logs are outside `artifact.digest` and `content_signature`. A
module with a stray `notes.md` under `logs/` ships it at its next recompile (S125).

## 2026-11-04 — RM340: the VRS-coverage warning points at the record that explains its no-ALT rows (patch, on `main`)

**compiler, enricher** — When an attested `verification.json` carries an `rsid_coordinate_agreement` record
saying the injected Ensembl snapshot has no record for some authored rsIDs, the no-ALT line of
`vrs_coverage_incomplete` now names that record. Those rows' empty ALT is explained there, and a newer
snapshot may fill it (S127). The line's existing phrase is unchanged and leads it. The phrase the enricher
writes is now one constant, `compiler.SNAPSHOT_UNPLACED_PHRASE`, shared by writer and reader. No new
warning code.

## 2026-11-04 — RM339: an interrupted snapshot pull no longer reads as complete (patch, on `main`)

**enricher** — A snapshot pull now writes `pull-record.json` from the remote listing before its first
download. A pull that stops part-way therefore names the files it never got: every parquet resolver reports
the lane absent instead of present, and the next `cache pull`, `cache prepare` or `ensure_*` fetches only
what is missing. Before, a cache holding 3 of 25 whole chromosome files was trusted, and `enrich` would
have resolved against it (S126). A cache with no record, built locally or pulled before this release, is
compared with the published listing once; with no route to the Hub it is used as it is, with a warning. A
download that times out names `HF_HUB_DOWNLOAD_TIMEOUT`. New in `locations`: `PULL_RECORD_FILENAME`,
`parquet_footer_ok`, `snapshot_record_missing`.

## 2026-11-04 — a new major of an upstream: the liaison maps it, and a cap needs a proven break (seats, on `main`)

**repo** — The person's rule, written into the liaison's and the lead's primings. The liaison decides what
blocks adopting a new major of an upstream and hands the lead an adoption map. A dependency is capped only once
the new major is shown to break something here, and the cap is lifted once support is integrated. polars 2 and
duckdb 2 broke nothing that RM343 and RM344 do not cover, so neither is capped. The lead caps a dependency
only as a safety, when the liaison is unavailable and work has to move. No package changes.

## 2026-11-04 — RM343: a query-shape test reads duckdb 2.0's `Hash Join` (patch, on `main`)

**enricher (tests)** — duckdb 2.0 prints the join operator as `Hash Join` where 1.x printed `HASH_JOIN`, so on
a fresh install, which takes 2.0 under `duckdb>=1.1.0`, one test failed although the plan is the same hash join.
The assertion now reads the name in either spelling. The rest of the enricher suite passed under 2.0.0 (the
liaison's run), so duckdb stays uncapped. No package changes.

## 2026-11-03 — the triage seat's kit watchers replace the hook-armed inbox watcher (repo tooling, on `main`)

**repo** — Since the seating, the triage seat's watchers in `.blueprints.toml` wake it on a consumer's note.
`watch.inbox` is the kit's file watcher on `CONSUMER_SUGGESTIONS.md`, with the same 150 s settle; `watch.inbox-commits`
catches an item pushed to `origin` instead. The old pair would have rung a second time on every note, so it is
removed: the `UserPromptSubmit` hook `.claude/hooks/arm_triage_watcher.py`, the wrapper
`.claude/wake-on-suggestions.sh`, the watcher `.claude/watch-suggestions.sh` and their test
`schema/tests/test_triage_watcher.py`. `.claude/settings.json` now holds no hook. Triage confirmed its kit watcher
fired on the real S125–S127 edit before the removal. [CONSUMER_TRIAGE_LOOP.md §1](CONSUMER_TRIAGE_LOOP.md#1-setup)
describes the seat's watchers, and the gist's `watch-inbox.sh` is no longer adopted here. No package changes.

## 2026-11-03 — triage of S125–S127: four items filed, one doc fix (docs only, on `main`)

**docs** — The triage seat's first pass answered the three consumer items that had sat in the inbox,
uncommitted, since October. None had been worked on anywhere, and all three reproduced against the
code. Filed as patches: RM337 (a file under `logs/` that is not `*.log` is dropped from a green compile
with no warning), RM339 (an interrupted snapshot pull leaves a cache every caller reads as complete),
and RM340 (the VRS-coverage warning does not point at the `verification.json` record that already
explains its no-ALT alleles). RM338 records the undecided half of S125, which files under `logs/` ship.
`TABLES.md`'s `overrides.csv` section now says that a hand-written uncited `literature.csv` row (RM147)
is an addition the refusal there does not cover. No package changes.

## 2026-11-03 — the repository runs on seats: lead, pm, triage, liaison (docs only, on `main`)

**repo** — Four standing seats from the seats kit replace the two-seat description in
[RELEASE_CYCLE.md § Seats](RELEASE_CYCLE.md#seats). The pm sizes minor and major scopes, the lead executes them,
triage keeps the consumer inbox and the patches on `main`, and the liaison reads upstream releases. Their primings
are in `docs/seats/`, now listed in `mkdocs.yml`'s `not_in_nav`; the seat pull requests had left
`test_nav_and_not_in_nav_partition_the_docs_directory` red. No package changes.

## 2026-11-03 — RM327, in part: `tradeoff` is a reserved column name (patch, on `main`)

**format** — `tradeoff` joins `vocab.RESERVED_NAMES_0_4`. The maintainer decided that a trade-off (an allele `protective` on one trait and `risk` on another) is **computed** from a per-trait benefit/harm table, never authored. That table is RM327's minor half and is not built yet. Reserving the name keeps a hand-set column out before the computed one lands. longevitymap v2 has trade-off loci to write, and this is the word an author would reach for.

**What changes for you.** A `tradeoff` column on any authored table was already refused by `extra="forbid"`. It is now refused with a specific reason that points to `negatives` for describing a trade-off today, and says that `direction: contested` means something else. Every reserved-name error now lists four names instead of three. No module's acceptance changes, and no digest moves.

## 2026-10-02 — RM320: PubMind's table is CC BY-NC-ND 4.0, so a module carrying it compiles only as non-commercial (patch, on `main`)

**enricher** — WGLab answered in writing ([WGLab/PubMind#5](https://github.com/WGLab/PubMind/issues/5)) that the PubMind table ANNOVAR and Zenodo distribute is CC BY-NC-ND 4.0. `PUBMIND_TERMS` now records `commercial_use=False`, `share_alike=False` and `redistribution=True`, with NoDerivatives in `notice`. Before, every axis was `None`.

**What changes for you.** A module whose `sources.csv` carries a freshly written `pubmind` row now **refuses to compile** under `unstated` or `commercial` and compiles under `non_commercial`. Before, it compiled under any declaration and `manifest.sources` named `pubmind` in `unknown_terms_sources`. `pubmind build` gains `--use` and skips under `unstated`, as `clinpgx build` does, and `cache rebuild` applies the same gate to the lane. Pass `--use non-commercial` (or `JUST_DNA_USE=non-commercial` for `scripts/rebuild-caches.sh`). `draft-panel --source pubmind` is still not gated, and its warning now names the licence. `pubmind publish` still refuses, now because the snapshot is adapted material that NoDerivatives bars sharing.

**A module drafted before this keeps its all-null `pubmind` row**, because a `sources.csv` merge never overwrites a recorded row. It goes on compiling as before. To record the terms, delete the `pubmind` row and re-draft.

## 2026-09-30 — RM316: a local-allele field is resolved through `LAA` before an element rule applies (patch, on `main`)

**format / docs** — `annotated_alt` is defined by ALT index, and VCF 4.5's local-allele fields (`LAD`, `LPL`, …) order their values by the sample's `LAA` instead. A consumer whose merged file carries only `LAD` would read another allele's depth. The rule's printed meaning and SCHEMAS.md now say to resolve the local field to its global equivalent through `LAA` first, as the spec recommends. Text only; no new rule.

## 2026-09-30 — RM315: the VCF cardinality table is all of 4.5's reserved keys, so `INFO/RUC` is checked (patch, on `main`)

**format** — `vocab.VCF_FIELD_NUMBER` held only Tables 1 and 2 of VCF 4.4, which left out the keys §3 and §4 reserve, among them `RUC`, the field `binning` names for a repeat count. A `source_field=INFO/RUC` with no element rule therefore drew no warning. The table now transcribes every key VCF 4.5 reserves, and `CICN` joins the INFO/FORMAT collision set. `VCF_NUMBER_MEANINGS` covers 4.5's `LA`, `LR`, `LG` and `M`. **Existing modules may see `vcf_pointer_unselected_element` or `vcf_pointer_key_collision` on pointers that were silent before**, with the same codes as always. None of the shipped examples does.

## 2026-09-30 — RM314: a reference block's extent is read per sample, from FORMAT `LEN` first (patch, on `main`)

**format / docs** — `VariantRow.callable_from`'s description and SCHEMAS.md's VCF-reading contract told a consumer to find a gVCF reference block by INFO `END`. VCF 4.5 made `END` the maximum over every sample's FORMAT `LEN`, so on a multi-sample file it credits one sample's block to another's positions: a confident absence where nobody called. The rule now reads `LEN` first and `END` only where `LEN` is absent, and a `.` GT inside the sample's own earlier block is that block's call. Text only; single-sample and 4.4 files read exactly as before.

## 2026-09-30 — RM288: the CPIC and PharmVar builders and the PGx drafter export their error families (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher** — `cpic_build.ERRORS`, `pharmvar_build.ERRORS` and `pgx_draft.ERRORS` are callee-owned
tuples of every type each surface raises, and every caller in the tier catches `<module>.ERRORS` instead
of spelling its own list (RM310 was such a list missing one member). An AST test refuses a caller that
spells the list. `draft --use commercial` against CPIC now prints `DRAFT FAILED` instead of a traceback.

## 2026-09-30 — RM283: a ClinPGx build says when its archive has gone quiet (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher** — A ClinPGx build that downloads now `HEAD`s its archive and two sibling archives, records
their `Last-Modified` in `release.json` as `archive_last_modified`, and warns (never refuses) when the
lane's archive is 180 days or more behind the newest sibling. RM175's incident, a fourteen-month-old
archive still answering 200, would have been named on the first build.

## 2026-09-30 — RM263: a DOI's PMID, through Europe PMC (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher** — `lookup_citation(doi=…)` / `hint citation --doi` with no PMID now asks Europe PMC which
PubMed record the DOI names (`EuropePmcClient.pmids_for_doi`, new) and offers it as an advisory, never a
fill, then asks PubMed which paper that is. Crossref's title and PubMed's are reported as two `info`
findings; several PMIDs withhold the advisory and are named; none is reported as Europe PMC's answer.

## 2026-09-30 — RM258: the literature pass records how the fulltext question ended, and asks an outage again (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher** + **format** — A Europe PMC or BioC 5xx used to read like "no copy": the row was written on
the abstract and merge-not-clobber never asked again, so an outage became a permanent abstract-only pin.
`literature.csv` gains the derived column **`fulltext_status`** (`retrieved | absent | unreachable`,
vocabulary `VALID_FULLTEXT_STATUS`), and a later run re-asks only the fulltext question for a pinned row
that is `unreachable`, or null and not already matched against a fulltext (rows written before 0.8, asked
once). Both clients gain `fetch_fulltext`, which raises the new `FulltextUnavailable` for an unanswered
request; `fulltext()` keeps its old contract.

## 2026-09-30 — RM272: `EnrichmentResult` names three answered-but-withheld states (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**enricher** — `unanchored_rsids` (live Ensembl's one-sided indel whose anchor base could not be read,
RM268; transient), `non_nucleotide_rsids` (every allele either Ensembl rung gave is not a base, RM271;
permanent) and `reference_rejected_loci` (per locus, the indel the reference showed is a different
event, RM274). Each rsID is in exactly one list and still in `unresolved`. The logs are unchanged.
`resolver.lookup_loci` takes an optional `non_nucleotide=` collector, and `EnsemblResolver` gains
`non_nucleotide_rsids`.

## 2026-09-30 — RM278: `compile --ensembl-reference` and `--ba1-threshold` (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**compiler** — The `compile` command gains `--ensembl-reference` (stamps
`manifest.compilation.ensembl_reference`, which a CLI compile could not set before) and
`--ba1-threshold`. `test_cli_parity.py` now asserts the command's options equal `compile_module`'s
parameters minus a declared set of four, each with its reason (the auto-discovered log, provenance,
logo and readme paths).

## 2026-09-30 — RM300: the manifest counts rows and variants per ClinVar tier (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**format** + **compiler** — `stats.pathogenic_count`/`benign_count` fold a tier pair each, so a
catalog could not split `pathogenic` from `likely_pathogenic` without reading the artifact. Two new
optional `Stats` fields, `clin_sig_counts` (authored rows per tier) and `clin_sig_variant_counts`
(distinct variants per tier), keyed on every `VALID_CLIN_SIG` member with zeros included, from the
effective `clin_sig`. The existing counts keep their meaning. Outside `artifact.digest`; a 0.7 reader
ignores them.

## 2026-09-30 — RM313: the QUAL warning that stated the spec backwards is retired, and the true finding replaces it (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**compiler** + **format** — RM57's `quality_floor_inverted` told authors that a high QUAL on a
reference record means the position is probably variant, and recommended GQ. VCF §1.6.1 item 6 says
QUAL is the confidence in what ALT asserts, so a high QUAL there is a confident reference call, and GQ
is conditioned on the site being variant. The same rows (`requires_callable` with a QUAL floor) now warn
as **`qual_floor_on_reference_evidence`**: the reference block such a row is decided from usually
leaves QUAL missing, so the floor cannot be read. No field is recommended. `quality_floor_inverted`
stays in `VALID_WARNING_CODES`, emitted by nothing, and is declared in the new
`vocab.RETIRED_WARNING_CODES`; `QUAL_INVERSION_PHRASE` is replaced by `QUAL_REFERENCE_EVIDENCE_PHRASE`.
The new code is an old-reader break, in `INTEGRATION_0_8.md`.

## 2026-09-30 — RM308: a conclusion naming another genotype warns at `validate` and `compile` (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**compiler** + **format** — RM279's rule ran only on the authoring surface (`hint`, `lint_rows`), so a
module nobody linted compiled green under `--strict` with two conclusions swapped. It now runs in the
pre-flight as **`conclusion_names_other_genotype`**, a new member of `VALID_WARNING_CODES` (an
old-reader break, in `INTEGRATION_0_8.md`), one sentence per reason: a swapped pair, or text copied from
a neighbour. A warning in both modes.

## 2026-09-30 — RM275: two fact-table rows under one merge key that disagree now warn (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**compiler** + **format** — `frequencies`, `gene_metrics`, `literature`, `gene_validity`,
`clinical_assertions`, `gwas_effects` and `expression_effects` had no duplicate rule, so two rows under
one merge key stating different values compiled green under `--strict` and a consumer read whichever
came first. They now warn in both modes as **`fact_rows_contradict`**, a new member of
`VALID_WARNING_CODES`. That is an **old-reader break**: a 0.7 `just-dna-format` refuses a manifest
carrying the code, recorded in the new `INTEGRATION_0_8.md`. Refused from 1.0.

## 2026-09-30 — RM241: `reverse` writes back every spec field the manifest carries (0.8, uncut)

**Cut as 0.8.0 on 2026-11-05**, with the rest of the `0.8` branch; the entry below was written while the
line was uncut.

**compiler** — `reverse_module` now reads the artifact's `manifest.json` for the whole spec header: the
`module:` block's display fields, `version`, `genome_build`, the defaults' `curator`/`method`,
`license`, `weighting`, `authorship`, `authority_precedence` and `panel`. The README and logo are copied
back after a hash check. Before, the display block was rebuilt from the module name and the rest was
dropped, and the round-trip test passed because both identity digests leave the manifest out; it now
also compares the manifest's authored projection. **Surface:** `reverse_module(icon=, color=)` and the
CLI's `--icon`/`--color` default to `None` rather than `"database"`/`"#6435c9"` (the fallback for a
bare parquet directory is unchanged), and `compiler.reverse` gains `REVERSE_RECONSTRUCTED` and
`REVERSE_EXCLUDED`. No digest moves.

## 2026-09-29 — RM310: a CPIC outage during `cache rebuild` is a failed lane, not a traceback (patch, on `main`)

**enricher** — `caches._rebuild_cpic` now catches `cpic.CpicError`, which `CpicClient` raises on a
transport failure or a 5xx. Before, it escaped `cache rebuild` and `rebuild_caches`, so every lane
after CPIC was neither built nor reported. A new test walks `CACHE_LANES` and asserts every adapter
returns a failed outcome for its builder's documented errors.

## 2026-09-29 — RM290: each overridable table states whether an unmatched correction can mean the source caught up (patch, on `main`)

**format** — `overrides.OverlayTarget` gains `vindication` (`sole` / `withheld` / `none`, closed as
`VINDICATION_READINGS`) and a mandatory `vindication_reason`. `VINDICATING_OVERLAY_TABLE` (a string)
is replaced by `VINDICATING_OVERLAY_TABLES` (a frozenset read off the registry). Only
`clin_sig_concordance.csv` is `sole`, so **no finding moves** and no manifest changes. A caller
importing the old constant should switch to the set (nothing in the ecosystem did). RM311 carries the
`gene_validity` case, which is a value comparison rather than an absence.

## 2026-09-29 — RM307: the Atlas client waits on a pacing gate, at the measured interval of zero (patch, on `main`)

**enricher** — The AlphaGenome Atlas showed no throttle up to 21 calls/s (about 1,270 a minute, 3,570
calls in all), so `atlas_client.ATLAS_REQUEST_INTERVAL` is `0.0`. `AtlasClient` now waits on a
`net.PacingGate` once per attempt, so `client.gate.spent` counts Atlas attempts like every other
client's, and `AtlasClient(..., gate=)` / `connect(..., gate=)` take a shared gate with a real interval.
Behaviour for an existing caller is unchanged. The measurement is in ALPHAGENOME_ATLAS.md § 6.7.

## 2026-09-28 — RM279: `hint` names a conclusion written for another genotype (patch, on `main`)

**compiler** — `hints.inspect_rows` on `variants.csv` (so `just-dna-compiler hint variants.csv` and the
creator's `lint_rows`) now warns on the `conclusion` column when the text names genotypes built from
the locus's own alleles and never the row's own, and gives the line of the row carrying the genotype it names. A
swapped `C/C`/`A/A` pair shows as two findings pointing at each other. Over 653,706 diploid rows it
fired 10 times, all real. It does not run at `validate` or `compile`: that half needs a new warning
code, which is a minor (RM308). The rule is `just_dna_compiler.conclusion`.

## 2026-09-28 — RM280: the Atlas client retries in the house layer, and `JUST_DNA_HTTP_RETRY_ATTEMPTS` reaches it (patch, on `main`)

**enricher** — The AlphaGenome Atlas channel no longer retries inside grpc. `connect` opens it with
`grpc.enable_retries = 0` and the vendored service config minus its `retryPolicy`
(`atlas_client.channel_options()`), and `AtlasClient` retries each RPC itself under
`attempt_floor(5)` with upstream's backoff. Before, grpc capped the retries at five and
`JUST_DNA_HTTP_RETRY_ATTEMPTS` could not raise them. Now it can, like every other client. The retried
statuses are the ones `_translate` maps to `AtlasUnavailable`, so **`INTERNAL` is now retried**, which
upstream's config never did. Exceptions and their types are unchanged. A caller sees
`AtlasUnavailable` after the last attempt, as before. The client still has no pacing gate (RM307).

## 2026-09-28 — `ga4gh.vrs` capped below 2.4 until RM304 records the VRS version (patch, on `main`)

**enricher** — The dependency is now `ga4gh.vrs>=2.3.3,<2.4`. VRS 2.1.0 (2026-09-01) normalizes an
ambiguous insertion to the smallest repeat unit where 2.0 took the greatest, which moves that
allele's `ga4gh:VA.` id. vrs-python has not implemented it yet (issue #637), and a stored `vrs_id`
does not say which VRS minted it. Without the cap, the first release that ships the rule would make
a fresh `enrich` mint ids that disagree with `resolution.csv`, gnomAD and ClinVar-GKM, with nothing
to say why. The locked version stays 2.3.3, so nothing mints differently today. A consumer that needs
`ga4gh.vrs` 2.4 (metakb's server pins a 2.4 alpha) conflicts until RM304 lifts the cap.

## 2026-09-28 — RM297: the ClinPGx currency check no longer refuses on an annotation a row never cited (patch, on `main`)

**enricher** — `enrich_clinpgx` (`clinpgx check`) stops at a row's cited `annotation_id` when the
snapshot does not hold it, instead of comparing the row against another annotation that shares its
category (S122: a withdrawn `1A` read as *"ClinPGx says 3"*). The warning names three readings
(withdrawn, mistyped, never a ClinPGx accession) and what the snapshot holds there. A row citing no
`annotation_id` whose category or triple match carries another level is still reported. Both land in
the new `ClinPgxResult.withheld` and in `warnings`, coded `clinpgx_annotation_not_in_snapshot` and
`clinpgx_level_differs_from_uncited_annotation`. **`strict` is loosened for these rows:** they no
longer refuse. A difference reached through the row's own cited annotation still refuses, and its text
is unchanged. `verification.json`'s `pgx_evidence_level` counts both lists in `findings` and names the
codes in `detail`, so an unchanged module does not publish a lower number. A cited id with no match at
all used to be an `unmatched` miss and is now a finding. RM298 is the per-row source column that would
let a withdrawal refuse again.

## 2026-09-28 — RM289: two author-facing sentences say what is true (patch, on `main`)

**format** — `PgsRow.training_ancestry`'s description said the score was *validated in* those
superpopulations. It now says *developed and evaluated in*, naming the PGS Catalog's development and
evaluation samples, which are the two stages the enricher's `pgs_metadata_agreement` check compares the
cell against. No value, field or digest moves.

**enricher** — The declared-use gate's skip for a source whose terms are unknown kept its leading
phrase (*"terms could not be established, so the data is not used"*) and now says that no declared use
changes the outcome, then quotes the terms' recorded `notice` and `license_url`. For PubMind that is
why its terms are unsettleable, not a constant left unfilled (S99).

## 2026-09-27 — RM301: a client reads its credential from `.env` without exporting the file (patch, on `main`)

**enricher** — Constructing `EutilsSettings`, `CrossrefClient`, `PmcIdConverterClient` or
`PharmVarClient` no longer writes the working directory's `.env` into `os.environ`. The same holds for
the retry floor, the PharmVar rebuild guard, the AlphaGenome key and the HuggingFace token reads. Each
reads its one variable through the new `locations.env_value`: an exported value wins, and the `.env`
beside the working directory is read without being exported. A credential kept only in `.env` still
arrives, whatever the call order (RM100). **Behaviour change a host may notice:** code that read a
`.env`-only variable from `os.environ` *after* constructing one of these clients, relying on the
enricher to have exported it, now sees nothing. The cache resolvers still export, and
`load_dotenv_file=False` still declines that. Reopens RM102's credential half, from S124.

## 2026-09-27 — RM299: the `stats` ClinVar counts say what they count (patch, on `main`)

**format** — `Stats.pathogenic_count` and `Stats.benign_count` now say they count authored
`variants.csv` rows, one per genotype, whose legacy boolean folds a tier pair (`pathogenic` +
`likely_pathogenic`, `benign` + `likely_benign`). `clinvar_count` says the same about grain. Before,
the description read *"Rows flagged ClinVar-pathogenic"*, and a catalog showed
`just-dna-seq/pathogenic`'s 617,822 as that many pathogenic variants (S123). No value moves, and no
field is added. Per-tier counts are RM300, a minor.

## 2026-09-27 — release numbering: one number per cut, from `v0.7.4`

**Process only.** From the next cut, every package that changed since the previous tag takes the
tag's number (a skipped number is legal), unchanged packages keep theirs, and each floor names its
dependency's current version, so it is the release number exactly when that dependency moved. So `v0.7.4` will publish each moved package as 0.7.4.
`v0.7.3` (format 0.7.1, compiler 0.7.2, enricher 0.7.3) is published and stays as it is. The rule is in
[RELEASE_CYCLE § Patches](RELEASE_CYCLE.md#patches).

## 2026-09-27 — `v0.7.3`: format 0.7.1, compiler 0.7.2, enricher 0.7.3 (a patch, cut from `main`)

**All three packages move, each by a patch, and the intra-workspace floors move with them** (compiler
needs format `>=0.7.1`; enricher needs format `>=0.7.1` and compiler `>=0.7.2`), because the workspace
pins each floor to its dependency's current version. Nothing adds a field,
table, parameter, public function or warning code. The sweep gate over the 16 reference modules,
compiler 0.7.1 against this cut from one spec root, moved **nothing** on any axis
(`content_signature`, manifest fields, parquet bytes, parquet schema, warnings), so a compiled module
needs no recompile for the compiler's sake. The corrections are in what the enricher derives, and a
module picks them up by re-running it.

- **format 0.7.1** — RM264: the quote-counter descriptions.
- **compiler 0.7.2** — RM264's docstring and RM277's `quote_counter_stale` remedy text.
- **enricher 0.7.3** — RM268, RM271 (the Ensembl rungs), RM273 (MITOMAP events, CIViC left-alignment,
  PubMind), RM274 (same-size indels settled with the reference), RM276 (STRchive's own grade), RM277
  (stale literature pins re-fetched), RM293 (MITOMAP `:` deletions). Each entry below says what moves.
- **Tests and examples** — RM291 (a consumer-join test against a normalized ClinVar slice) and RM295
  (`cyp2d6_structural`'s CYP2D6*4 coordinate).

**After upgrading**: `just-dna-enricher enrich <spec> --rederive` for `resolution.csv`, the literature
pass online for a stale `literature.csv`, and `just-dna-enricher cache rebuild --only mitomap_miss`
(a derived lane, never published). No HuggingFace snapshot changed.

## 2026-09-27 — RM293: MITOMAP's `:` deletions are anchored on rCRS and joined (patch, on `main`)

**`just-dna-enricher` only; a corrected derivation of a derived lane.** MITOMAP writes a deletion with
an empty alt (`m.7402del`, `refna=C`, `regna=:`), and the miss lane called those 39 rows unmintable,
citing Principle 2. The lane has vendored rCRS since RM273, so it now anchors each on the base before
it (after checking MITOMAP's bases against rCRS) and joins it. On the local parents: unmintable
47 → 8, photocopy 663 → 686, rated_miss 1 → 2, unrated_miss 385 → 400. Rebuild the lane
(`just-dna-enricher cache rebuild --only mitomap_miss`); it is never published. RM293.

## 2026-09-27 — RM295: `cyp2d6_structural` places CYP2D6*4 where GRCh38 has it (patch, on `main`)

**A reference-example correction; no package changes.** The example stated CYP2D6*4's splice variant
at `22:42127941 C>T`, where GRCh38 has `G`; it is `rs3892097` at `22:42128945`. Both rows moved and the
example was re-closed. Anyone who copied the old coordinate from the example should move it too.
Found by RM291's consumer-join test.

## 2026-09-27 — RM291: a test that joins every reference example the way a consumer does (patch, on `main`)

**Tests and fixtures only; nothing in any package moves.** `compiler/tests/test_consumer_join.py`
compiles every GRCh38 reference example and joins each allele row on `(chrom, pos, ref, alt)` against a
bcftools-normalized ClinVar slice (`assets/consumer_join/`). 614 distinct allele keys ClinVar carries
join; the 2 misses (SHOX, spelled one base right) are pinned to RM270. It also found RM295, below.
RM291, postmortem M4.

## 2026-09-27 — RM274: an indel the allele strings cannot decide is settled with the reference (patch, on `main`)

**`just-dna-enricher` only; a corrected derivation of the fill, declared here (Principle 3).** When an
rsID-only row's genotype and the resolved locus name indels of the same size with different content,
`hosting_verdict` withholds and the locus used to be kept regardless. `enrich` now reads the GRCh38
reference around the locus and slides its indel across the repeat: if the genotype's payload is one of
its spellings the locus is kept (same event), and if not it is **dropped from `resolution.csv`** and
named in one warning, because the genotype belongs to a different variant. Offline or unreadable, it
stays undecided and kept, as before. **What moves:** a module whose genotype named a different
same-size indel than its rsID's locus now resolves that row to nothing instead of to the wrong
coordinate. RM274, postmortem P2.

## 2026-09-27 — RM276: `draft-repeats` names a locus STRchive itself doubts (patch, on `main`)

**`just-dna-enricher` only; notes, no schema or field.** STRchive grades every locus, and a drafted
row for `DMD` (graded *Refuted*) looked exactly like `HTT`'s. `draft-repeats` now names a drafted locus
graded `Refuted` or `Disputed` (DMD, DIP2B, NIPA1, POLG) and counts `Provisional` apart as not yet
curated. Both modes, never a gate. Carrying the grade into the module is RM294, a minor. RM276,
postmortem P4.

## 2026-09-27 — RM273: three enricher surfaces stop keying an indel on its spelling (patch, on `main`)

**`just-dna-enricher` only; corrected derivations, declared here (Principle 3).**

- **The MITOMAP-minus-ClinVar lane joins on events.** Both sides' indels are left-aligned against a
  vendored rCRS (NC_012920.1) before the join. **Every machine's `mitomap_miss` lane is stale until it
  is rebuilt** (the lane is derived and never published; rebuild it with `cache rebuild --only
  mitomap_miss`): on the same parents, photocopy 655 → 663 and rated_miss 6 → 1, because five
  of the six "new" calls were ClinVar's own at another anchor. A MITOMAP draft from an older build
  still carries them; rebuild the lane.
- **A CIViC-drafted indel is left-aligned.** The ClinGen registry's anchor is HGVS's 3′-most point, so
  a drafted indel in a repeat was right of every caller's spelling (`rs72613567`: `4:87310241 A>AA`,
  now `87310240 T>TA`). Rows drafted earlier keep their spelling; drafting only appends.
- **PubMind's withheld-indel warning states a count**: its indels are not left-normalized, 5,158 of
  20,006 provably so from the row alone.

No new field, parameter or public function. RM273, postmortem P1; RM293 filed for the `:` deletions.

## 2026-09-27 — RM277: a stale literature pin is re-fetched, so "re-run the pass" works (patch, on `main`)

**`just-dna-enricher` + `just-dna-compiler` (warning text only).** The compiler's `quote_counter_stale`
told the author to re-run the literature pass, and the pass never refetched a pinned citation, so the
remedy could not work; the enricher CLI said to delete the sidecar instead. Now the pass re-fetches a
pinned citation whose quote count no longer matches `studies.csv` and re-checks its quotes, and both
tiers say the same thing: re-run online (offline keeps the pin). A corrected derivation of a derived
row (Principle 3): a re-run over a sidecar that predates its quotes rewrites those rows. No schema,
field or code change. RM277, postmortem P5.

## 2026-09-27 — RM271: neither Ensembl rung serves a non-base allele as a locus (patch, on `main`)

**`just-dna-enricher` only; a corrected derivation, declared here (Principle 3).** Both Ensembl
rungs wrote allele strings that are not bases into `resolution.csv` as `status=resolved`: live REST's
literal `dbSNP_novariation` as a `ref` (`rs2100212723`), and the snapshot's empty alt, `<.>`, IUPAC
placeholders (`<R>`, `<Y>`), `N` runs and N-masked chrY refs. Every read now keeps only the
`^[ACGT]+$` alleles: a non-base `ref` withholds the locus, a non-base alt is dropped, and a locus with
no alt left is withheld.

- **What moves:** `alts` narrows where a placeholder or `N` allele sat beside real ones
  (`rs33946775`, HBB: `CA,CC,CG,<R>` → `CA,CC,CG`); loci with no base allele leave the table; an rsID
  REST answers with none is now `not_found` (Ensembl records no variation there), with a warning. An
  existing sidecar keeps its old rows: delete it or run `enrich --rederive`.
- The snapshot no longer calls such an rsID "not in the injected snapshot"; one warning names them.
- No new public surface; a structured result field for these rsIDs is RM272, a minor.

## 2026-09-27 — RM268: the live Ensembl REST rung anchors a one-sided indel (patch, on `main`)

**`just-dna-enricher` only; a corrected derivation, declared here (Principle 3).** Nothing added to
any schema. The live REST link used to copy Ensembl's `-/C` and interbase `start` straight into
`resolution.csv`, so `rs8176719` (ABO O1) resolved to `9:133257522 ref='-' alts='C'`: a `ref` the
allele grammar refuses, one base right of every VCF record. It now reads the base at `start - 1` and
prefixes every allele, so the same rsID resolves to `9:133257521 T>TC`, the ClinVar/dbSNP spelling. A
one-sided deletion (`AGTAAG/-`) anchors the same way; strings with no `-` are untouched.

- **What moves:** any `resolution.csv` row the live REST link wrote with `ref='-'` or an `alts` member
  `-` gets a new `start`, `ref` and `alts`. Only rsIDs the snapshot misses reach that link. An
  existing sidecar keeps its old row (merge, never clobber): delete it or run `enrich --rederive`.
- **When the anchor base cannot be read** (sequence service down, or a contig outside the refget
  table) the locus is withheld. An answer with every locus withheld is `resolve_rsid` →
  `(None, "ensembl-rest")`: no row, the key stays unresolved, and the rsID is named by its own
  warning, apart from `unreachable_rsids`.
- The GraphQL rung withholds a one-sided node and lets REST answer; its convention is unprobed.
- **No new public surface.** The first commit added `EnrichmentResult.unanchored_rsids`,
  `EnsemblResolver.read_base` and `sequences.grch38_base_reader`, each minor-class and so not legal on
  `main`; the fix-forward commit made the reader private and dropped the field. A structured list is
  RM272, for the `0.8` branch.

RM268; RM267 (the snapshot's one-base-early insertions) is still open.

## 2026-09-27 — triage S117–S119: the haplotype convention written down, three items filed

**Docs and one code comment; no behaviour change.** TABLES.md § `haplotypes.csv` now states the rule
the phase-ambiguity check already computes with: a haplotype carries the reference at every site of
its gene that it does not list, closed-world per module. It also says the `*1` exemption silences only
the used-but-not-defined warning and infers no definition, so a gene whose reference has another name
(NAT2 `*4`) defines it with reference-matching rows. The `_REFERENCE_HAPLOTYPE` comment claimed `*1`
can never appear in `haplotypes.csv`. That was probed false and is corrected. S118.

Filed, not built: **RM267** (Ensembl's VCF dump anchors a class of insertions one base early, so
`resolution.csv` can serve a different event; `rs8176719`, ABO O1, is one), **RM268** (the live REST
rung writes `ref='-'` at the interbase `start`), and **RM269** (a hemizygous diplotype has no row,
since `haplotype_b` is required; a 1.0 item under P8). S117, S119.

## 2026-09-25 — RM264: the 0.7.x manifest's quote counters say what an abstract-only miss is (patch, on `main`)

**`just-dna-format` (next patch), descriptions only — nothing added, removed or retyped.**
`Literature.quotes_found` no longer claims to count fulltext hits only, and it and `quotes_unchecked`
now send a reader to `abstract_only_count`: a manifest reading `quotes_found: 0, quotes_unchecked: 0`
beside `abstract_only_count > 0` checked nothing against a body. A FAQ entry gives the per-row
reading (`quote_source` = `abstract` beside `quotes_found` = 0 is unsettled). The field that settles it
outright is RM256's `quotes_checked`, a minor's, on the `0.8` branch. S109.

## 2026-09-25 — RM262: a DOI lookup names the paper it found

`just-dna-enricher` only, inside the uncut **0.8** line. Additive: a new class and method beside
`CrossrefClient.exists`, whose signature is unchanged. A minor.

- `lookup_citation(doi=…)` / `hint citation --doi` now fills `title`, `journal`, `year` and
  `first_author` from the Crossref record it was already fetching, and adds an `info` finding
  `DOI <doi> names: '<title>' (…) — existence is not identity, …`. A record with no title says so.
  With a PMID given too, PubMed's record fills the fields and the DOI's title is reported beside it
  (S113).
- `CrossrefClient.work(doi)` → `CrossrefWork`; `literature.crossref_bibliographic` parses a `/works`
  message the way `bibliographic` parses an `esummary` record.
- **Behaviour change on a failure leg:** a 200 from Crossref whose body is not a Crossref record now
  withholds (`exists=None`) where it used to answer `True`. A maintenance page is not evidence that a
  DOI exists.

DOI → PMID is filed as RM263.

## 2026-09-21 — just-dna-lite adopted the 0.7 line (format 0.7.0 / compiler 0.7.1 / enricher 0.7.1)

**Consumer-side record, no change to any package here.** Written by the just-dna-lite side under the
working agreement that cross-repo integration changes are noted in this file so parallel work in the
other repos is not surprised. What INTEGRATION_0_7 § 3 asked of the reference consumer, and what it did:

- **Change 0** — `cache pull` → `cache prepare`: shipped as `pipelines prepare-caches` over
  `caches.prepare_caches()` rather than the enricher's console script, because that script cannot be
  imported in a workspace that also installs dagster (**S107**, filed today in
  `CONSUMER_SUGGESTIONS.md`: the Atlas gencode is protobuf 7.35, dagster pins `protobuf<7`, and
  `google.protobuf.runtime_version.VersionError` is neither of the two types RM247's guards catch).
  just-dna-lite mounts the enricher's Typer app behind a guarded import that catches that type and
  mounts a stub `enrich status` naming the reason when it fires.
- **Changes 1–3** — nothing to do, and recorded as such: no warning-prose matching on the consumer
  side, no derived-CSV reads on the consumer path, no reader of `manifest.verification`.
- **Check 4** — `statistical_test` and `confidence`/`confidence_unit` render in the report's study
  table, each column only when some study on the variant carries it; `confidence` renders with its
  unit or not at all.
- **Check 5** — `pharm_variants.pmid` renders as a PubMed-linked *Citation* row beside *Evidence level*.
- **Check 6** — `requires_callable=True` now excludes a row from reference-genotype restoration
  (`restoration.hom_ref_rows`); `False` and null are both kept, so the shipped corpus is unmoved.
- **Check 7** — `clin_sig_concordance.parquet` is discovered and joined on `(variant_key, genotype)`;
  a `discordant` row renders an *Authorities disagree* note naming `opposed`. Nothing resolves the
  split. No reference example carries the table, so the consumer's test builds one from
  `ClinSigConcordanceRow`.
- **Check 8** — not read. **Check 9** — `contested` passes through `_effective_direction` with sign 0
  and no colour, and the word reaches the reader.
- **Pins**: format `>=0.7.0`, compiler/enricher `>=0.7.1`, registry `>=0.26.1`. Both public registry
  instances answered `registry 0.25.2 / format 0.7.0 / compiler 0.7.0` on the day.

One thing found on the way that is not the format's: the same relock floated `agno` 2.9 → 3.0.10,
whose MCP toolkit imports the mcp 2.x names, against a consumer-side `mcp<2.0` cap written for agno 2.
Unrelated to this repo; recorded because the symptom (the whole CLI dead at import) looked like S107
until the traceback was read.

## 2026-09-25 — RM260: the three largest modules are packages, under the same import paths

`just-dna-compiler` and `just-dna-enricher`, inside the uncut **0.8** line. **No surface change**: every
dotted path importable before resolves to the same object, `--help` is byte-identical, and every
reference example compiles to identical bytes (`compiled_at` aside).

- `just_dna_compiler.compiler` (was one 492 KB file) is 16 submodules: tables, load, the per-concern
  checks, validate, pipeline, manifest, parquets, reverse.
- `just_dna_enricher.cli` (244 KB) has one `*_commands` module per source or command group, with the
  app assembled in `__init__` in its original order. The `just_dna_enricher.cli:app` entry point is
  unchanged, and `python -m just_dna_enricher.cli` still works.
- `just_dna_enricher.enrich` (152 KB) is `subjects`, `outcome`, `build_declaration`, `orchestration`,
  `verification_records` and `resolution_csv`.

Each `__init__.py` is a re-export shell kept for the published paths; RM260 removes them at 1.0. A
consumer that monkeypatches a name on one of these modules must now patch the submodule where it is
looked up. Two tests here had been reaching the live network that way without failing. Every
source-reading guard walks the packages, and each was proved red on a planted defect.

## 2026-09-25 — `just-dna-enricher` 0.7.2: the CLI imports beside `protobuf<7`, and the frequencies leg asks about every allele

**`just-dna-enricher` moves alone; `just-dna-format` stays at `0.7.0` and `just-dna-compiler` at
`0.7.1`.** A patch cut from the `0.7` branch rather than from `main`: RM256, which landed in between,
adds a manifest field and is therefore a minor, so it waits for 0.8 with RM257 (a new `bioc=`
parameter) and RM259 (a new public function). What the patch carries is the two entries below plus a
test that now arranges the absent snapshot it asserts. Neither touches a model, a parquet or the
manifest, and the enricher's floors are unchanged.

- **RM254** — the release blocker for just-dna-lite (S107): every command died at import beside
  dagster's `protobuf<7`. See its entry below.
- **RM255** — `hint variant --frequencies` asked gnomAD nothing for a multi-allelic locus (S108). See
  its entry below.

## 2026-09-24 — RM259: a GRCh38 position to the genes worth asking the Atlas about

`just-dna-enricher` only, inside the uncut **0.8** line. Additive: one public function, so a minor.

`gene_spans.genes_covering(chrom, position)` returns every MANE gene whose span plus the 512 kb
attribution horizon covers the position, or says why there are none (`no_snapshot`,
`no_gene_within_horizon`). It is a query hint for a row that authors no `gene` (S112: 252 of 1,033
longevitymap rows). Each candidate goes to `enrich_expression(spec, gene, chrom=, start=, end=)`, and
the Atlas names the gene on what it returns. Nothing writes a candidate into `variants.csv`. Expect
dozens of candidates: 50 at HFE H63D and 34 at APOE.

## 2026-09-24 — RM257: the literature pass reads an author manuscript through PMC's BioC service

`just-dna-enricher` only, inside the uncut **0.8** line (a minor). Additive: one new client and one new
`enrich_literature(bioc=)` parameter, with no schema or compiled-output change.

A record Europe PMC flags `isOpenAccess: N`, which covers most NIH author manuscripts, was never asked
for fulltext, so its quotes were checked against the abstract only (S110: Kunkle 2019, whose rows live
in two body tables). The pass now asks PMC's BioC text-mining service for any citation with a PMCID
that Europe PMC did not serve. Tables are kept and the reference list is dropped. It runs on the
E-utilities pacing gate, and the licence columns stay what Europe PMC said. **Rows already in
`literature.csv` are not re-asked**: delete it and re-run to pick this up. That a 5xx also leaves a
pinned abstract-only row is filed as RM258.

## 2026-09-24 — RM256: the manifest published an abstract-only miss as a checked quote

`just-dna-format`, `just-dna-compiler` and `just-dna-enricher`, inside the uncut **0.8** line. **A minor**:
one new optional manifest field.

An abstract-only citation stores `quotes_found=0, quote_source=abstract`, which is not a verdict, and
the enricher's pass report already counted it as unchecked. The manifest's `literature` block counted
only null rows as unchecked, so 24 quotes on one paywalled paper published as `quotes_found: 0,
quotes_unchecked: 0` (S109). The block now carries **`quotes_checked`**, in quote units: the quotes a
retrieved text settled, found or missed. Read `quotes_found` against it; `quotes_authored -
quotes_checked` is what nothing established. The rule is `LiteratureRow.quotes_checked()` and the
enricher's report uses the same one. `quotes_unchecked` keeps its meaning (a count of citations), and
its description now says so. Null on manifests compiled before this release.

## 2026-09-24 — RM255: `hint variant --frequencies` asked gnomAD nothing for a multi-allelic locus, and said nothing about it

`just-dna-enricher` only, shipped in **0.7.2**. A patch: an advisory surface, no authored schema,
no compiled output.

`_lookup_frequencies` kept only loci whose `alts` held one allele and returned silently when none did
— so for a common GWAS lead SNP (`rs3752246` is `19:1056493 G>C,T`) no request was made and no finding
appended, and an empty `populations` read as *"gnomAD has no data"* (S108). Every allele of every
resolved locus is now asked about in one batched call, a caller's `alts=` filters that set, and the
three ways the question cannot be put each say so. `gnomAD has no record for …` is per allele.

**One additive key on an advisory payload**: a `populations` row carries `allele`, `variant_id` and
`vrs_id`, since a multi-allelic locus answers with one row per ancestry group per allele; the CLI's
`population` line leads with the allele. `hint.vrs_id` is filled only when exactly one allele answered
(`@vrsid-per-alt`).

## 2026-09-21 — RM254: the CLI died again beside anything pinning `protobuf<7`, and the guard that was meant to hold it caught two of three types

`just-dna-enricher` only, shipped in **0.7.2**. **A patch, and a release blocker
for the reference consumer**: just-dna-lite (S107) installs the enricher beside dagster, which pins
`protobuf<7`; the Atlas bindings RM247 regenerated are stamped protobuf 7.35.1 and refuse an older
runtime with `google.protobuf.runtime_version.VersionError`, which is neither `ImportError` nor
`RuntimeError`, so both RM247 guards let it through and every command in the tier died at import.

- **`atlas_protos.ATLAS_IMPORT_FAILURES`** — `(ImportError, RuntimeError, VersionError)`, bound once
  in the stdlib-only module and named by all three guards (`alphagenome_check`, `expression`, and the
  lazy one inside `_atlas_client_or_none`). The RM247 walk asserts the name, not a per-guard set.
- **`[atlas]` floors `protobuf>=7.35.1`**, the gencode stamp, read off the generated file by a test
  as the grpcio stamp already was. A co-install that cannot satisfy it now fails to resolve instead of
  at import; one that does not ask for the extra imports cleanly.
- **A third absence**: `client_absence()` names a runtime older than the gencode with both numbers.
- A subprocess test simulates the gencode refusal and asserts the console entrypoint still imports.

## 2026-09-20 — S102–S106: a drafter that claimed absence, a recipe that refused on its own stubs, a table that photocopied the module, and a gate that ignored the file it read

`just-dna-enricher` and `just-dna-compiler`, shipped in **0.7.1** (they landed after the cut commit and
before the tag, which is what PyPI carries). Five consumer reports from one session building a PGx panel: four answered as
shipped and one filed as a design item with its message half shipped. None needed a schema change —
every fix is a message, a lookup, or a derived table's contents, so the class is a patch in both tiers.

- **RM249 (S102) — `draft --drug azathioprine` on TPMT said the snapshot had no row for it, and the
  snapshot had 35, every one keyed on TPMT *and* NUDT15.** `recommendations()` rightly keeps
  single-gene rows only; the explanation for the empty result had three arms and the true one was
  unreachable from a snapshot. Both CPIC clients gain `partner_genes(gene, drug)`, asked first when a
  drug comes back empty, and the message names the partner and RM28. Warfarin, which has no
  recommendation row at any arity, keeps its own arm, reworded to say so. Measured on the snapshot and
  recorded on RM28: 18 of 103 drugs are pair-keyed, six pairs, arity never above 2.
- **RM250 (S103) — `scaffold` then `draft`, the reference README's own recipe, refused on
  `<<REPLACE>>` in three fields the draft never reads, and offered `genome_build=` as the remedy,
  which is `enrich()`'s parameter and no drafter's flag.** `spec_genome_build` now looks past the
  scaffold's stubs — only those, and only outside the build cell; a misspelt key or a placeholder in
  `genome_build` still refuses, quoting the diagnosis the placeholder sentence had been hiding. The
  compiler's `append_rows` names a scaffold stub row by its line and says to delete it or scaffold
  without `--kind`, instead of calling the file broken.
- **RM251 (S104) — a row authoring both an rsID and a coordinate was copied into `resolution.csv` as
  `source=authored` with no `ref`/`alts`, so every CPIC-drafted module compiled with *"VRS allele
  identity covers 0/N"*.** The same run had looked the rsID up for the pair check and discarded the
  answer. Such a row now takes the forward branch when the reference knows its rsID: the link's loci
  are recorded, an id mints, and the compiler's `_verify` compares two independent values instead of
  the module against itself. **This changes what a re-run of `enrich` writes into a derived sidecar,
  not what the compiler derives** — a recompile of an untouched module is byte-identical, so the
  release record (RM126) has nothing to declare. The caveat is for authors: a table written before
  this keeps its `authored` rows under merge-not-clobber — delete `resolution.csv` or run
  `--rederive` to record the reference's answer — and a module whose authored pair disagrees with
  Ensembl then warns in `best_effort` and refuses in `strict`, which is the finding the old branch
  could not produce.

- **RM252 (S105) — `pgx` said "cpic forbids sale and no use was declared" about a module whose licence
  table recorded `declared_use=non_commercial` for CPIC, and asked the author to assert it again.**
  `licensing.effective_declared_use` reads the module's own recorded declaration for that source at
  that layer when the flag states none, at all nine gates that have a module. The flag outranks the
  file in both directions, `unstated` on disk is not a declaration, and a leg with no row (PharmVar)
  still asks. `PgxResult.recorded_use` and the summary line say where a declaration came from.
- **RM253 (S106), filed — a repeat-count star allele has no home a diplotype can name.** UGT1A1 `*28`
  is `TA(8)` at rs3064744; `<CNV:TR:n>` is a length, `repeat_alleles.csv` is a bin, and neither is a
  name. Two message fixes shipped with the filing: the notation warning names the symbolic spellings
  the format holds and says the *drafter* does not translate CPIC's `DELTCT`/`INSCGGG`/`TA(8)` into
  them, and DPYD's HGVS-named diplotypes are no longer reported as copy-number notation.

## 2026-09-20 — `just-dna-enricher` + `just-dna-compiler` 0.7.1: four false-pass checks, and a CLI that could not import itself

**`just-dna-enricher` and `just-dna-compiler` move; `just-dna-format` stays at `0.7.0`** — a partial
cut, the shape `v0.6.3` and `v0.6.4` already used, where the lower tiers sat at `0.6.1` and the
enricher's floors named them. The compiler moves **because the enricher needs it to**: `resolver`
imports `just_dna_compiler.resolution_findings`, a module RM244 added after `v0.7.0` was published, so
an enricher wheel floored at `>=0.7.0` raised `ModuleNotFoundError` in a clean venv. Nothing new
crossed into `just-dna-format`, so it does not move.

Three defects, all the same class: **a check that could not run answered as a check that passed.**

- **`AcmgReport.clean` returned `True` for a run that consulted no ACMG SF list.** `clean` was `not
  self.mismatches`, and `mismatches` selects only the verdicts `not_listed` and `denied`; a run that
  obtained no list gives every row `unchecked`, so the set came back empty. `version=None checked=0
  clean=True` and `version=3.3 checked=13 clean=True` were both `True` and meant opposite things, with
  `if report.clean:` taking the first for a pass. **Reachable on a fresh install** — every cache lane
  empty is exactly that. `clean` is `bool | None` now and withholds on both non-comparison arms.
- **`alphagenome check` with no `ALPHAGENOME_API_KEY` raised `ValidationError`** where it was supposed
  to attest *nobody asked* (RM242). The branch wrote `skipped(CHECK, "unchecked")`, and `"unchecked"`
  is not a member of `VALID_VERIFICATION_SKIPS`. Repaired to `offline`, guarded by an AST walk over
  every literal `skipped()` reason in the workspace rather than by pinning the one branch.
- **A gate answered yes or no without carrying why it was a no** (RM235): a registry outage reported as
  a broken identifier, and an unreachable EFO reported as clean. One property over four registries.

**Also in this release, with no behaviour change**: RM244 (the nine resolution findings both tiers emit
now speak through one builder — four sentences reworded, listed in that entry), RM246 (the mode ladder
is one mechanism), and RM245 (the scenario corpus points at symbols rather than line numbers).

**RM247 — the version that generates the Atlas bindings and the version that runs them are one
number.** `[build-system] requires` resolves in an environment `uv.lock` does not constrain, so
`grpcio-tools>=1.68.0` meant *newest on PyPI*; `protoc` stamps its version into the generated bindings,
and those raise at import on an older runtime `grpcio`. With the runtime floored at `>=1.68.0` the
wheel could not import itself, and because two modules import `atlas_client` at module scope, `enrich`,
`draft` and `literature` — which touch no Atlas code — died with it. The build tool is now pinned at
`==1.83.1` with the runtime floored at `>=1.83.1` (the pair RM192 measured, and the version `uv.lock`
already resolved, so not a floor bump in RM192's sense), both guards catch `RuntimeError` as well as
`ImportError`, and a test imports the console entrypoint — which nothing did before, so this used to
read as thirty-eight broken test modules rather than as a dead command.

**Two guards were corrected, and both corrections are improvements rather than concessions.** `test_an_intra_workspace_floor_names_the_version_being_cut` asserted that a floor equals
*the depender's own version*, which is only the same thing as the truth while all three packages move
together. It was written on 2026-08-31 in the commit that repaired a real floor lag, and it took the
cadence of the three cuts before it for an invariant — outlawing, retroactively, the enricher-only
shape this repository had already shipped as `v0.6.3` and `v0.6.4`. The rule is now **a floor names the
current version of the tier it imports**, which catches the original incident exactly as well (`format`
at `0.7.0`, `compiler` declaring `>=0.6.6`) and costs nothing when one tier is patched alone. Its
sibling `test_every_member_carries_the_same_version` asserted the cadence directly and is gone.

And that restated rule turned out to be **necessary but not sufficient**, which only a clean-venv
install showed: it compares a declaration against the *local tree*, where every module exists by
construction, so it cannot see an import of a module the published dependency does not carry.
`test_a_cross_tier_import_exists_in_the_version_its_floor_names` reads the dependency's modules off the
`v<floor>` **tag** and fails on exactly that — the same incident the floor rule was written for
(`0.7.0`'s compiler importing `just_dna_format.overrides` under a `>=0.6.6` floor) arriving by a route
the rule did not watch.

## 2026-09-18 — RM245: the corpus points at symbols now, because 53 of its line numbers rotted in one session

**Internal corpus only**, no code and no dependency. A consumer needs to do nothing.

Every scenario in `features/` named its emission site as `# source: <path>:<line>`. RM244 and RM246 were
ordinary code changes — an import block, a shared module, a dataclass field — and afterwards **53
scenarios' lines pointed outside the function they had been written against**. None was wrong about the
code; every one was wrong about where the code is, and the registry-tagged half had to be realigned four
separate times during that work.

`# source:` now names the file, `# anchor:` names the symbol, and **an anchored scenario carries no line
number at all** — there is nothing left to decay, since a symbol moves with the thing it names. The
symbol is resolved through `ast` rather than grep, because the name appears in its own docstring and in
every caller. The alignment check improved with it: *the emission site is inside this symbol's range*,
with no slack constant, rather than *within three lines of this number*.

**225 of 228 scenarios are anchored.** The three line-only ones are the sites no symbol names — two
module-level `vocab.py` entries for `@reserved` verification-check members, and a module docstring — and
a scenario with neither a line nor an anchor is refused rather than pointing at a whole file.

The recovery is worth a line of its own: deriving each anchor from its *current* line would have written
the existing drift in permanently, so each was resolved against the revision its number belonged to — a
realigned tagged scenario against today's tree, an untouched structural one against the pre-session
commit — and then resolved forward. The conversion went green on the first run over both alignment
checks, which is the evidence it was right.

## 2026-09-18 — RM246: the mode ladder is one mechanism, and the `@ladder` set grew from four codes to seven

**No behaviour change and no message change.** Every check escalates in exactly the modes it did
before; what moved is how a check *says* that it escalates.

`strict` means *reproducible artifact*, and a check whose severity is the mode said so in three
unrelated shapes: `(errors if strict else warnings_out)` for four codes; an `if strict:` that moved the
same messages into `errors` and also suppressed the symbolic-allele drop; and
`ResolutionOutcome.strict_errors`, where three codes pair a warning with a **different, longer** refusal.
The third is not a variant of the first — quoting the warning describes a compile that succeeds, and
quoting the refusal quotes a sentence `best_effort` never emits — which RM149's first pass could write
down and nothing could enforce.

`just_dna_compiler.ladder` is now the one mechanism: `LadderFinding(warning, refusal=None)` and
`route(findings, strict=…)`. The pairing case is the general one and a plain escalation is it with
`refusal=None`, which makes *the two modes say the same thing* a claim rather than an inference from
which spelling a function used. `ResolutionOutcome` **derives** both `warnings` and `strict_errors` from
one list of pairs, where two separate fields could each be populated without the other.

What stays two things, deliberately: what the compile does with a refusal. Resolution aborts immediately
under a `strict resolution:` prefix; the allele-membership refusals accumulate because an author wants
all of them. That is caller policy, not severity.

The corpus guard is the proof rather than the bookkeeping. `@ladder` was a judgement written four times;
it is now an equality over **seven** codes, and the three that had been `@ladder` in prose only are
members of the same walked set. The walk also had to be corrected from per-function to per-construction
attribution — the first cut credited nine plain warnings as ladder members because they share
`resolve_from_table` with two real ones — and a second guard refuses the retired `(… if strict else …)`
spelling by name, since a walk keyed on one constructor cannot see a check that picks a list instead.

## 2026-09-18 — the one `# DRIFT:` the corpus was carrying is repaired

COMPILER.md's **validate-by-redundancy** table gave the rsid↔coordinate check the severity *warning*
with no qualifier; its own **mishap matrix**, a thousand lines further down, gave the same check
*⚠️ warning / ❌ refuses*. Two of our own tables disagreeing about whether a `strict` compile builds on a
contradiction between an authored pair and the injected table — and the matrix is the half the code
agrees with, because `resolution._verify` appends to `strict_errors`.

The table row now reads *warning / error in `strict`*, which is how the two rows directly under it
already spelled the same behaviour. The `# DRIFT:` marker in `features/compiler/mode_ladder.feature` is
gone and the scenario keeps the history in prose: the finding came from writing the severity down as a
scenario and noticing there were two places to read it from, which is the corpus's argument in one line.

Marking it rather than fixing it was deliberate — a round that silently repairs what it finds cannot be
audited — and `features/README.md` now says that the marker is for the interval between finding and
deciding, and that none stands open.

## 2026-09-18 — RM244: the nine findings both resolution tiers emit now speak through one builder

**No schema change, no dependency change, no new tier.** Four warning sentences moved; the two the S61
consumer thread quotes did not.

The compiler's `resolution.py` and the enricher's `resolver.py` are twins that deliberately share their
warning codes — same finding, same remedy, one channel — and shared none of their **words**. Nine codes
are emitted by both and seven pairs were a different sentence: `rsid_unresolved` read *"not found in
resolution table, position remains unset"* in one tier and *"not in the injected Ensembl snapshot"* in
the other, and a consumer grepping either one found half the emitters.

`just_dna_compiler.resolution_findings` is now the nine builders both tiers call. They live in the
compiler rather than the format tier because the enricher already imports
`just_dna_compiler.resolution.genotype_fits` — that package is already the shared resolution vocabulary
— and because the enricher's deprecated `ensembl_cache` route goes away at 1.0. They return `str` rather
than a `CodedWarning`, so the literal `CodedWarning("<code>", …)` stays at each tier's own emission site.

**A `None` argument omits its clause, and four of the omissions are recorded decisions rather than
conveniences.** Twice S61 — the enricher's snapshot leg may not say *position remains unset*, nor *not an
error*, because `lookup_variant`'s live leg has not run and may still place the variant. Once S33 — the
compiler's per-rsID expansion accumulator is not ported into the route that is being removed. Once
structural — only the positional fill can name which tables a cross-build skip left unjoined. And
`ambiguous_pick` takes the event as a slot, because the compiler reports a label the table already
carries while the enricher is *at* the choice, where that table state does not exist yet.

**What moved**, declared rather than silent: the compiler's `rsid_unresolved`, its
`rsid_without_resolution_label` and its positional cross-build skip, and the enricher's
`resolution_not_injected` remedy. Two tests that pinned a sentence now derive it from the builder.

The corpus guard is part of the story rather than a bystander: it caught a broken message-keyed dedupe,
77 `# source:` anchors an import block had shifted, and a narrowing introduced by the widening RM244
required. `# text:` now searches **beside** the emission site rather than instead of it, because a
sentence assembled from a shared skeleton and a caller's literals legitimately lives in two files.

## 2026-09-13 — RM149 second pass: a code is not a text, and the algebra had no values in it

**Corpus and guard only, no code change, no dependency.** A consumer needs to do nothing.

The first pass closed three registries as equalities and the second pass asked whether that was the same
thing as coverage. It was not, in four ways.

**A code is not a text.** Nine resolution findings are emitted by the compiler's `resolution.py` *and*
by the enricher's `resolver.py`, and **seven of the nine pairs are a different sentence** under the same
code — `rsid_unresolved` reads *"not found in resolution table, position remains unset"* in one tier and
*"not in the injected Ensembl snapshot"* in the other. The per-code equality accounted for all nine
while the corpus held none of the enricher's words for any of them, and a warning's text is what a
consumer greps. The equality now keys on `(code, tier)` — the tier read off the `# source:` path, not
off the feature directory — and `features/enricher/resolution_warnings.feature` is the nine in the
enricher's own words. Exactly one of the nine — `rsid_no_hosting_locus` — agrees with the compiler
verbatim, and one more is a prefix of it; the scenarios say so, because that is a fact about the pair
rather than a reason to write nothing.

**The house algebra was covered as a mechanism and not as a recorded value.** `tri_state.feature` had
Kleene OR, the withhold, `classify` and `restate`, and none of the columns that carry a three-valued
answer into a published artifact: five of the nine members of `VALID_FREQUENCY_STATUS`,
`VALID_RESOLUTION_STATUS` and `VALID_AUTHORITY_CALL_STATUS` appeared nowhere in the corpus — including
`not_covered`, the member the gnomAD Y-PAR probe exists to justify. Six scenarios now cover them.

**`@ladder` was a hand-kept set over a walkable one.** The mode ladder's first mechanism is
`(errors if strict else warnings_out)`, so the codes reachable from a function carrying that shape are
derivable, and they are exactly the four that were tagged. Asserted as the fourth equality, beside a
guard that no `CodedWarning`/`ran`/`skipped` is called through an attribute — every AST walk in the file
matches an `ast.Name` callee and would skip one in silence.

**Ten `# source:` lines were imprecise and two were wrong.** Reading the 105 structural scenarios — the
ones carrying only *the line is inside the file* — found anchors on a blank line, a bare `"""`, a bare
`return [`, and two that named the wrong subject entirely: *a total function cannot decide a
three-valued answer* pointed at a comment about a length constant when the rule is
`mitomap.vcep_clin_sig`, and *an absent input is the unknown arm* pointed at the concordance block in
`vocab.py` when the rule is `needs_recompile`. Not rot — no source file here has changed since the
corpus was written — so they were authored that way and nothing could say so.

The corpus is now **13 files and 228 scenarios**, 118 registry-tagged and 110 structural, with 182
quoted phrases checked against real string literals. **RM149 stays open**: still a draft nobody has
read, and the second addendum in [ROADMAP_0_8.md](ROADMAP_0_17.md#rm149--expected-behaviour-lives-in-prose-and-the-prose-is-where-two-readers-split)
carries the two scoping questions it answered with a measurement — why refusals without a code have no
registry to walk, and why the phrase check's file scope is right.

## 2026-09-13 — RM149 drafted: a scenario corpus at `features/`, and the guard that makes it a registry

**New top-level directory, no code change, no dependency in any tier.** A consumer or downstream repo
needs to do nothing; the corpus is internal and does not publish.

RM149 asked for our described scenarios as Gherkin and had stood parked on four questions. Two are
answered by the ask itself and are recorded as assumptions rather than decisions: the direction is
**code → Gherkin** (the files describe what the code does, there are **no step definitions**, and
`behave`/`pytest-bdd` are not added anywhere), and the corpus lives at the **repository root** rather
than under `docs/`, which keeps the P3 publishing question open instead of answering it by side effect.

`features/` is 12 `.feature` files and 213 scenarios across the three tiers. Scope is decided by
registry rather than by taste, which is the third question: three walked sets are covered in full —
`VALID_WARNING_CODES` (73), `VALID_VERIFICATION_CHECKS` (26) and `VALID_VERIFICATION_SKIPS` (8). Round-trip
fixed points are deliberately out, on RM149's own argument that prose adds nothing to an equality a
test already computes.

New: `schema/tests/test_feature_corpus.py`, beside the other guards that walk the repository rather
than a tier. It asserts set equality over each registry and reports a symmetric difference, so a new
warning code without a scenario fails — `@registry-completeness`. Two of its assertions are what make
the corpus worth more than the prose it stands beside, and both were proven by reintroducing the defect:

- a `@code:X` scenario's `# source:` must sit within three lines of X's own `CodedWarning` call, and
  a `@check:`/`@skip:` one within three of its `ran`/`skipped` site;
- every phrase a step quotes on a `Then`/`And`/`But` step must be a real substring of a real string
  literal in the module named, because a warning's text is an API and a paraphrase is a different claim.

Two of those were narrower than they read on the first pass and were widened after measuring: the
phrase check was keyed on a verb before the quote and covered 46 of 162 phrases, and the `@check:`/
`@skip:` alignment did not exist, so eleven `# source:` lines silently went stale when this session's
own two fixes inserted comment lines above them. Both widenings found real defects. Of 213
scenarios, **108 carry a registry tag and are aligned and 105 are structural** — measured 2026-09-13 —
and the structural ones have no call site to check against, which the roadmap addendum states as a
known cost rather than leaving implied.

A message built by one module and coded by another needs a `# text:` line naming where the words live,
so the code is checked against the emission site and the phrase against the module that holds the
sentence — the boundary where a code goes missing.

**RM149 stays open**: this is a draft nobody has read. Its dated addendum in
[ROADMAP_0_8.md](history/ROADMAP_0_8.md) carries the measurement the item was waiting for — four findings in
the first pass, two of them filed and fixed as RM242 and RM243 — and says what a review should push on.

## 2026-09-13 — RM243: four per-command counts in the paragraph that refuses to state a total

**Documentation plus two walking guards.** No code behaviour changes, nothing to do on any consumer side.

ENRICHER.md's *which of these attest* paragraph refuses to state a total — *a number in prose is a
registry nothing iterates* — and then gave a count for each of four commands. They summed to **17 of the
24 emitting members of `VALID_VERIFICATION_CHECKS`**: `enrich()` said six and emits eight (it gained
`published_refutation` with RM170 and `evidence_status_currency` with RM160), `check-identifiers` said
three and emits five (the two PGS members, RM163), and `clinpgx check-labels`, `litvar coverage` and
`alphagenome check` were never in the sentence at all. `enrich._verification_records`' own docstring
carried the same wrong six.

Repaired the way RM218 repaired the identical class inside `compiler.py`: **state the rule, not the
figure, and assert the property the figure stood in for.** The counts are gone from both places, the
attribution lives in the check table where it was already richer per row, and ENRICHER.md names the
*shape* of what went wrong rather than reproducing the four sentences — RM218's own guard caught its
repair's prose for exactly that, because a stale figure in quotation marks reads like the rule.

New in `test_enricher_doc_registries.py`: every emitting member's row has a `Where` cell whose
backticked `module.symbol` pointers all resolve to real modules, and no `attests <number>` may appear in
the reference. Both proven red by reintroducing the defect. The first guard is documented in the
roadmap entry as an invariant that was **wrong on the first attempt** — `Where` names the site of the
*comparison*, not the module that writes the record, so `reference_allele` is compared in `sequences`
and attested by `enrich`, and the obvious assertion fails on five correct rows.

## 2026-09-13 — RM242: `alphagenome check` with no API key raised instead of recording a skip

**Enricher only**, one literal and one new walking guard. No model, parquet or manifest change, and no
consumer surface moves. Nothing to do on any consumer side.

`alphagenome_check.check_variant_impact`'s no-client branch wrote `skipped(CHECK, "unchecked", …)` and
`"unchecked"` is not a member of `VALID_VERIFICATION_SKIPS` — it is one of the per-pass spellings that
vocabulary replaced, surviving in a single call site. `VerificationRecord` validates the field, so that
branch **raised `ValidationError`** rather than attesting that nobody asked. The path is the ordinary
one: a local AVI snapshot, a variant whose score straddles the threshold, no `--offline`, and no
`ALPHAGENOME_API_KEY`. The `--offline` branch three lines above it attested correctly, so the two
absences the module is careful to distinguish behaved completely differently.

Repaired to `offline` — *the check needs egress and the run had none*, which is what the member means —
with `client_absence()`'s sentence continuing to say **which** absence it is in `detail`, per the
vocabulary's own rule that the human sentence travels beside the key and never instead of it. A ninth
member for the case was considered and refused: the set exists to collapse six such spellings onto one
axis.

New: `enricher/tests/test_skip_reasons_are_vocabulary_members.py`, an **AST walk over every literal
`skipped(check, "…")` in the workspace** asserting each reason is a member. Red on the live defect
before the fix. Pinning the one branch was refused — it would pass the day another pass writes
`no_snapshot`. Found by the RM149 Gherkin drafting round rather than by a failing run, which is the
round's first code finding.

## 2026-09-13 — Genomi survey: what a genomics *runtime* annotates, and the seven gaps it exposes

**Documentation only** — a probe round, no code, no `RMn`. New:
[probes/GENOMI_SURVEY.md](probes/GENOMI_SURVEY.md), a competitor survey of
[`exon-research/genomi`](https://github.com/exon-research/genomi) at commit `1df4f5b` (version 0.1.0,
Apache-2.0), read from its source rather than its README.

The short finding is that genomi is a *runtime* — an agent's local index of one person's genome, plus
live fetchers — and not a competing artifact format, so its ~100 operations partition into reference
annotation (comparable), sample compute (consumer-side here, by the data-agnostic goal) and agent
runtime (out of scope). Only the first bucket is compared. Its declared source roster is 29 entries,
but `adapter_status` splits it **15 wired against 14 `record_via_research`** — an agent reading a
page by hand — and its whole *authored* annotation corpus is thirteen records: ten hardcoded Python
dictionaries in `capabilities/nutrigenomics/catalog.py`, which is a `variants.csv` written in the
wrong language, plus three CYP2C19 star-allele markers in a JSON file. §7 was **run, not sketched**:
their MTHFR record is authored as a spec and `validate` refuses it — `studies.csv line 2 [pmid]:
Field required`, and `studies.csv is missing. Grounding evidence is mandatory` when the file is
dropped instead — then passes once a real PMID (7647779) is supplied. **That refusal is the gate
working, not a gap**: the folate claim has primary literature behind it and genomi cites the CDC's
summary of it, which is a curation shortcut rather than something we owe a slot for.

**The findings route to [RM188](history/ROADMAP_0_8.md), and all of them are 0.8.** A derived sidecar is a row
model plus a `VALID_SOURCE_LAYERS` member plus a parquet plus an enricher pass, so it touches format
and compiler and is minor-legal-and-minor-required under P3/P8; the same holds for
`out_of_scope_claims` as a new optional authored column. The one item that could still be a
`just-dna-enricher` patch on 0.7.x is Tier 3's PGxDB, and only if its probe finds something the
CPIC/PharmGKB/FDA lanes miss *and* that reduces to a check over existing tables, RM166's
`check-labels` being the shape. Their record also carries one
`effect_allele` where we carry a row per genotype, and encodes the APOE ε2/ε3/ε4 haplotype as an
English sentence in a string field, against `reference_examples/apoe_epsilon`, which already ships
the same two variants as six `haplotypes.csv` rows and six diplotypes.

**Nine gap rows, seven real, five of the seven gene-keyed** (the other two are locus-keyed and join
on `variant_key`): Open Targets target–disease and L2G,
drug target/mechanism (ChEMBL), pathway membership (Reactome/MSigDB), baseline tissue and cell-type
expression (HPA), regulatory-feature overlap (ENCODE cCRE), and perturbation screens (DepMap/ORCS);
PGxDB is the small ninth and the 1000 Genomes ancestry panel is charter-blocked. Every candidate
prices as a **derived sidecar via an enricher pass** on the `gene_validity.csv` template — half cost
under the 0.6 amendment — never as an authored table kind, because no author decides those cells.
The one authored-layer candidate is genomi's `out_of_scope_claims`, which is a third thing beside
`conclusion` and `negatives`: the popular claim a row exists to contradict.

HPO stays refused for the reasons already on record in [ENRICHER.md](ENRICHER.md) (its licence cannot
be established, and `genes_to_phenotype.txt` is a different grain), and the survey records what has
no analogue on their side either — heteroplasmy, repeat alleles, copy number, ACMG SF, MANE,
constraint, CIViC, AlphaGenome, the literature pack, licence-as-data, signing, the overlay and the
round trip.

## 2026-09-13 — the table reference says who fills each table, and the derived half gets a registry to say it with

**Docs plus a new `just_dna_enricher.producers` registry — no wire change, no schema change, no
behaviour change.** The site's per-table nav was one flat alphabetical run of CSVs, and no page said
which surface writes the table it describes.

**Two groups in the nav, read off the page rather than recomputed.** *Authored — a person writes them*
and *Machined — an enricher pass writes them*. The section a table lands in is literally the string its
own identity card prints, so the nav and the page cannot disagree about what a table is.

**Two new rows on every card.** An authored table gets **Drafted by** — every `DRAFT_PROVIDERS` entry
targeting it, with its kind, its `match_on` and a link to the module. A machined one gets **Written and
checked by** — the command as an operator types it (linked to the generated CLI page's own anchor), the
module, the sources, and the `VALID_VERIFICATION_CHECKS` members that pass attests while it writes.

**The derived half needed a registry, because it could not be answered at all.** A drafter has always
declared its `table`, so *who drafts me* was already walkable. For a derived table the writer's name
lived in a **comment** on `VALID_VERIFICATION_CHECKS`, the source was a `SourceRow` literal inside ten
passes, and the CLI help is prose — leaving the generator two options, hand-keep a mapping
(`@registry-not-a-list`, and the exact rot its own docstring refuses) or say nothing. `producers.py`
declares `DerivedProducer(table, command, module, sources, checks)` and every field is checked against
the registry that owns it: tables against `_FACT_TABLES`, sources against `licensing`'s `SourceTerms`,
checks against the vocabulary, commands against the live Typer tree — the same pinning
`CacheLane.build_command` has, after `cache status` printed two commands that do not exist.

**Two things the guards found while being written.** `pubmed` and `europepmc` have no `SourceTerms`,
which is `@per-article-terms` working as designed — declared as `SOURCES_WITHOUT_TERMS` with a reason
each, and asserted as an equality so a third one cannot join them by being typed, rather than the guard
being loosened. And the first draft of the authored fallback read *every row is written by hand*, which
sat on `licensing.csv` directly above *every pass that consults a source writes one* — two rows of one
card contradicting each other. It now says what it knows: no drafting provider targets the table.

**A `#anchor` in `TABLES.md` is a same-page link there and a dead one on every spliced page**, reported
by the build at `INFO` and by no test. The S101 fix added the first one. `_rewrite` now retargets a
`#<name>csv` to that table's page and **refuses** anything else, since a heading inside `TABLES.md`
cannot survive the split.

`_check` asserts both new rows against the registries at build time — a generated page needs an
assertion, not a green build, which this file has two recorded incidents of. Watched failing by dropping
a drafter from the rendered row.

## 2026-09-13 — RM235: a gate's verdict carries the reasons it is a `no`, and RM234 is retrofitted to it

**`just-dna-enricher` only — a new `verdict` module, two properties retyped, two CLI branches; no
parquet, model or manifest field changes.** In the tree and in no version anyone can install. Two
behaviour changes, both named below.

**RM235 as filed was refuted; what survives is S100's shape.** The item claimed that an unreachable
dbSNP or HGNC is counted as a broken identifier while an unreachable OLS4 reports clean. It was
measured on hand-built `IdentifierReport` objects carrying states the pipeline does not write for an
outage — `RsidStatus.state` is `live|merged|absent|withdrawn` and has no `unchecked` member, and
`check_identifiers` never populates `report.rsids` at all. Run against a port nothing listens on, the
ontology leg raises `IdentifierUnavailable`, and the CLI exits 1 with an `unreachable`
`VerificationRecord` for all five checks. A registry outage was already a hard refusal carrying a
structured reason (`@a-disagreement-with-a-document-may-be-in-the-instrument`).

What was real: `clean` is vacuously `True` when nothing was asked. `--strict` printed the unreadable
table and then exited **0** beneath *all identifiers current*. A terminal reader saw both halves; a
library caller reading the dataclass — which is how this arrived, as an MCP tool — saw only the
verdict.

**The shape is a result type, not a third truth value.** A gate has to choose an exit code, so a
build that cannot be certified is a `no`; the unknown rides beside the verdict rather than inside it.
`Verdict` is a frozen dataclass over a closed code vocabulary, falsy exactly when it carries codes,
and `if report.clean:` is correct across every shape this property has had. That is the one
documented exception to the house tri-state, and `verdict.py` carries the argument.

**The set holds errors, not non-answers.** `offline`, `tables_unreadable`, `stale_identifiers` and
`mismatched_assertions` are members. `not_requested` and `nothing_to_check` are not — a check the
caller switched off, or a module with no row a check applies to, is an honest non-answer reported
through the denominators that already exist, so `--strict --no-traits` does not start failing builds
for doing as it was told. `unreachable` is not a member and could not be: no path could set it.

**Behaviour change 1 — `check-identifiers --strict` newly exits 1** when a table carrying identifiers
is present and will not parse. It exited 0 with the diagnosis printed above it.

**Behaviour change 2 — `AcmgReport.clean` on `nothing_to_check` goes from `None` to a pass.** RM234
gave `None` to both arms of `not_consulted`; only one is an error. `offline` means no list was
obtained and fails; a list read against a module stating no `acmg_sf` cell is a module with nothing to
disagree about, and `check-acmg` now says so with `checked` beside it instead of withholding. The
attestation still records a skip on both arms, and the test asserting the two agree was narrowed to
the predicate they actually share, because an equality across that split would force one of them to
lie.

**A prose filter was the defect underneath.** `unreadable_tables` kept everything in
`*_tables_not_read` except the literal `"not present"`, so the row-taking call form's reason counted
as eight tables that would not parse — a property whose docstring promised *never merely absent ones*
and had stopped being true on a path the CLI never takes. Found by the existing identifier tests going
red against the new gate arm. Both benign reasons are one constant each now, written by the producer
and read by the filter; the structural repair (carry the roster's `read_errors` onto the report) is a
field and stays out of a patch.

`test_verdict.py` walks both call sites' `Verdict.of(...)` keywords with an AST pass and asserts set
equality against the vocabulary, so a member wired nowhere fails rather than describing a format
nobody has (`@registry-completeness`). Watched failing with a deliberately unwired member before it
was kept.

## 2026-09-13 — S101: `pgs.csv`'s page claimed a compile gate, and read a calibration term as a licence one

**`just-dna-format` and the docs — a `Field(description=…)` and two `TABLES.md` sections; no behaviour
changed, and nothing in the gate moved.** In the tree and in no version anyone can install.

`TABLES.md`'s `## pgs.csv` said *"a module citing an academic-research-only score cannot compile
without a declared use … that is the one place this table reaches the compile gate"*. It reaches no
gate at all. Measured on a scaffolded module carrying `PGS000001` at `research_tier=research_only`,
through `validate_spec(strict=True)`:

```
A. no licensing.csv at all                  valid=True
B. commercial_use=false, declared_use empty valid=False   # the gate, and it is licensing.csv's
C. declared_use=non-commercial              valid=True
```

**The conflation under it is the part worth recording.** `research_tier` is a *calibration* axis, not a
licence one — `research_only` pins as data that a score is a within-reference Z/percentile rather than
an ancestry-calibrated absolute risk, which is what `pgs.py` has said since the field shipped in 0.4.
Two unrelated senses of "research only" met in one paragraph. Wiring it to the gate is refused rather
than deferred: one field carrying a statistical frame *and* a licence term is the overloading Principle
5 forbids.

**The field's own description was silent in the same way** and is the third surface fixed. It read
`research_only | calibrated (VALID_RESEARCH_TIERS)` — a member list naming no axis, which is what let
the prose read it as terms (`@field-description-is-a-claim`). It now names the axis and says it reaches
no gate.

**Also stated, and settled rather than new:** `layer` names what a source *fed*, not which table it
fed, so every authored table is `annotation` and a PGS Catalog row reads as annotation-layer content in
the gate's error. There is deliberately no per-table member — `VALID_SOURCE_LAYERS` is a wire
vocabulary, and the last request for one was refused on the reporter's own argument (S82, RM147).

Reported by just-module-creator, who had the diagnosis right and asked for the behaviour reading if we
disagreed; their own dossier was teaching the correct thing before ours was.

## 2026-09-12 — RM234: `AcmgReport.clean` is three-valued, because it was `True` on a run that compared nothing

**`just-dna-enricher` only — no parquet, model or manifest field changes, and the release class is the
maintainer's call.** Landed after the 0.7.0 cut, so it is **in the tree and in no version anyone can
install**.

`AcmgReport.clean` was `not self.mismatches`, and `mismatches` selects the verdicts `not_listed` and
`denied`. A run that obtained no ACMG SF list gives every row the verdict `unchecked`, so `mismatches`
was empty and `clean` answered `True` — a comparison that never happened reporting as one in which
everything agreed. `version=None checked=0 clean=True` and `version=3.3 checked=13 clean=True` are the
two readings a caller could not tell apart, and `if report.clean:` took the first for a pass.

`clean` is now `bool | None` and withholds on both arms of a non-comparison: no list obtained, and a
list obtained that no row could be looked up in. It is `None` rather than `False`, because answering
`False` would say the module disagrees with a list nobody read.

**The attestation was already correct and that shaped the fix.** `verification_record` has always
returned a `skipped` record on both arms, so the persisted record never claimed a pass while the
in-memory property did. Rather than testing the same two conditions in two places, a single
`not_consulted` property names the arm and both read it; a test asserts `clean is None` holds exactly
where the record is a skip, across all five arms.

**For callers.** `None` is falsy, so `if report.clean:` was correct before and stays correct — the
CLI's green line uses that spelling and its now-redundant `and report.version` guard is gone. `if not
report.clean:` **newly fires** on an unconsulted run, which is the intended change. `check-acmg
--strict` gates on `mismatches` and never on `clean`, so no offline run newly refuses.

Reported as S100 by just-module-creator, who had already written the caller-side guard and filed it so
the next consumer would not have to. One existing test was asserting the defect.

**Filed alongside: [RM235](ROADMAP_HISTORY.md#rm235--one-property-over-four-registries-an-outage-reports-as-a-broken-identifier-and-an-unreachable-efo-reports-as-clean), open and more serious.** The same shape in
`IdentifierReport.clean`, which combines four registries and gates `check-identifiers --strict`'s exit
code: an **unreachable** dbSNP or HGNC is counted as a broken identifier (so a third party's outage
fails your build), while an unreachable OLS4 is dropped and reports clean. Not fixed here — its unknown
arm is per registry and combines under Kleene, which is a design rather than a one-line change.

## 2026-09-12 — the docs site gets a user-facing front (no version bump: nothing shipped in a package changed)

**Documentation only — no package version moves and nothing a consumer holds changes.** The site went
up carrying the material that already existed, which is almost entirely development record and tier
reference written for whoever maintains that tier; its home page was the README, whose first three
sections are *Develop*, *The docs site* and *Design docs*. A reader who has a compiled module and wants
to report on a genotype had nowhere to land.

**Four new pages, written for a reader rather than an author**, sitting in front of SCHEMAS / COMPILER /
ENRICHER and citing them: `index.md` (what this is, and which tier answers your question),
`GETTING_STARTED.md` (install, compile a reference example, verify it), `CONSUMING.md` (what is in an
artifact, the two digests, the join contract's two obligations, the licence axes) and `COMPILING.md` +
`ENRICHING.md` (the operator paths). They **restate no rule** — where a guide and a tier reference
disagree, the guide is the one that is wrong. Every command in them was run before it was written and
the output is quoted as it came back.

**The CLI reference is generated** (`scripts/gen_cli_pages.py`, a second `gen-files` script), walked off
the live Typer command trees at build time: of the order of a hundred commands and several hundred
flags across the two tools, which is exactly the shape `CLAUDE.md` already refuses to keep by hand. It
reads parameters through `param_type_name` rather than `isinstance`, and that is load-bearing — Typer
vendors its own copy of click, so `TyperOption` is **not** a `click.Option` and the first version wrote
every page with its argument and option tables silently empty.

**Two nav changes.** `navigation.sections` opens the top level, because Material folds every group until
the reader is inside it and the sidebar therefore read as a site documenting one tier — *Reference* with
nothing under it. And the roadmap ledgers (`ROADMAP`, `ROADMAP_HISTORY`, the two deferred files,
`RM_TOC`) leave `not_in_nav` for a *Releases* group: they were excluded so a reader was not wading
through shipped-roadmap rationale to reach the schema reference, which is true of a sidebar where they
sit beside it and false of a group somebody opens deliberately — and every reference page cites `RMn` by
number with nowhere to resolve one.

`schema/tests/test_docs_site_nav.py` now derives the generated-page prefixes from the `gen-files`
`scripts:` list rather than one hardcoded path, so a second generator is visible to the partition guard
instead of unknown to it.

## 2026-09-12 — [RM233](ROADMAP_HISTORY.md#rm233--main-was-red-on-two-jobs-and-green-on-every-local-run-and-the-difference-was-a-colour-code): a red `main` that was a colour code

**Test infrastructure only — no package version moves and nothing a consumer holds changes.** `main`
was red at `2001215` on both Python jobs while every local run was green. Two tests match a string
inside Typer's rich-rendered output; rich decides colour from the environment, so on a runner `--use`
arrives as three ANSI spans and the assertion reports a command missing a flag it declares. The second
failure, a diagnostic wrapped across the error box, was never environment-dependent — `CliRunner` pins
its own width, so no environment variable can widen it. Fixed in the two places the two causes live:
`TERM=dumb` in a root `conftest.py`, and the box-collapsing helper promoted out of one test module into
a shared `cli_text` fixture. The transferable half is that the helper already existed under a private
name, so the second caller that needed it wrote the raw match instead.

## 2026-09-12 — `docs/` renders as a site (no version bump: nothing shipped in a package changed)

**`docs/` is now a documentation site, built in place.** `mkdocs.yml` at the repository root, a `docs`
dependency group (`uv run --group docs properdocs build --strict -f mkdocs.yml`), and a CI job that
fails on a build warning and uploads the rendered site as a PR artifact. **Nothing moved**: every path
`CLAUDE.md`, `schema/tests/test_doc_links.py` and the `.claude/` tools cite is unchanged, and no file
was added to `docs/` — the home page (this repository's README, its links repointed) and the 119 API
pages come from the packages' own docstrings and are written into the build by `mkdocs-gen-files`.

**Nothing about a compiled module, a model, a manifest field or a CLI changed**, so no package version
moves and there is nothing for a consumer to do. Two things are worth knowing anyway:

- **The site's navigation is curated, not filtered.** The charter, the three tier references, the
  cross-tier and using-it documents, the two integration guides and this changelog are in the sidebar;
  the development records (the roadmap ledgers, the consumer inbox and its archive, the agent notes,
  the probe rounds, the design threads, the code-first audit) are built, linkable and searchable but
  absent from it.
- **It is published to <https://just-dna.life/just-dna-compiler/>** by `.github/workflows/pages.yml`
  on every push to `main`, through the *GitHub Actions* Pages source — no `gh-pages` branch, so the
  repository never carries a copy of its own output. That job holds `pages: write` and an OIDC token,
  which is why it is separate from `ci.yml`'s `docs` job: the PR-side build uploads a plain artifact for
  a reviewer and must stay runnable on a fork. The URL is a path beneath the organisation's custom apex
  domain, which a project site inherits rather than serving from `github.io`, and the path segment is the
  repository's canonical name — `just-dna-compiler`, this repository having been renamed, with
  `just-dna-format` redirecting. A `docs.`/`format.` subdomain was weighed and declined: a path costs no
  DNS and leaves one for every sibling repo. `schema/tests/test_docs_site_nav.py` asserts the two halves
  partition `docs/` exactly, so a page added to `docs/` without a place in one of them fails the suite
  rather than quietly rendering without a sidebar entry.
- **The builder is [ProperDocs](https://properdocs.org/) rather than `mkdocs`.** MkDocs 1.x upstream is
  unmaintained and the announced 2.0 removes the plugin system with no migration path; ProperDocs is a
  1.x continuation over the same `mkdocs.yml`, and `mkdocs-gen-files` and `mkdocs-literate-nav` already
  depend on it. The config keeps the `mkdocs.yml` name so that Zensical — the Material team's successor,
  Material itself having entered maintenance mode — stays a change of build command away. **Zensical was
  tried, not assumed:** it renders all 60 real `docs/` pages and `mkdocstrings` works under it, but it
  accepts `mkdocs-gen-files` and then ignores it, so the home page and every API page vanish with no
  warning. That one plugin is the whole distance to the switch, and `docs/AGENT_NOTES.md` carries the
  ten-minute probe and its pass criterion rather than an opinion to re-argue.

Heading anchors are slugified GitHub's way (`pymdownx.slugs.slugify`), which is what
`test_doc_links.py` has always verified them against; the first build without it reported 540 broken
anchors that were not broken.

## 2026-09-12 (latest) — RM232: a drafted row commits with its licence row too

**Cut as 0.7.0 across all three packages, with `v0.7.0` now at `2001215` on 2026-09-12** — the
maintainer settled the line and retagged at `65b9913`, so this entry is **inside** the cut rather
than the first of the next number, and the patch-versus-minor question its first draft left open does
not arise. The tag's history, kept because the hashes in INTEGRATION_0_7 § 5 only mean something
against it: first at `8b981f6` (2026-09-11), re-cut at `83b1674` when RM231 and a release-record
declaration landed after it, re-cut at `65b9913` when RM232 did, and moved once more to `2001215`
after S99 was answered, which is where it stands here and on `origin`. `dist/` is built from
`65b9913` and stays there: the delta to the tag is five documents and no code, no sdist carries
`docs/`, and a rebuild at `2001215` reproduces all six artifacts byte-identically. **So the readiness
commit no longer sits past the tag** — that sentence held for the first three positions and this entry
asserted it for a fourth it could not see, which is why INTEGRATION_0_7 § 5 now carries the position
as a measurement rather than a plan.

**Published to PyPI on 2026-09-12, 15:49–15:50 UTC, all three packages.** The six uploaded sha256
equal the six in INTEGRATION_0_7 § 5, so what is out is what that table describes.


RM231 closed the two-step tail in the eight enrichment passes and had to name **five exemptions** to
close its guard's roster. Two of them were one defect rather than two local ones, and this closes it:
a drafter's rows do not go through a writer of its own, they go through the compiler's
`draft.append_rows` / `append_partial_rows`, which had no `before_commit` to hand a callback to. So
`civic_citations.draft_civic_citations` and the drafting scaffold's `record_draft_provenance` recorded
the licence row only once the drafted rows were already renamed into place — and a refused merge (a
scaffolded module's unreplaced `<<REPLACE>>` row is enough, which is S98's own trigger) left drafted
rows in the author's tables with nothing recording what licensed them. `sources.csv` is the only file
the compile gate reads.

- **Both draft writers take `before_commit`** and thread it to all three of their `atomic_writer`
  sites. Optional, defaulted to `None`, so a caller that passes nothing gets exactly what it got
  before — see the release-class note above for why that is not by itself the number.
- **`drafting.licence_commit`** is the merge half of `record_draft_provenance` as a closure factory —
  one body, handed to every append a drafter makes. It fires **per table that actually writes**, which
  is the grain the row needs: hoisting the merge ahead of the appends cannot work, because `covered`
  is not knowable until the append is attempted (a run whose rows all `differ` covers nothing and must
  write no row), and binding it to only the first or only the last append leaves a table committed
  unlicensed whichever one turns out to be the no-op. The merge is never-clobber, so N firings record
  one row.
- **`record_draft_provenance` keeps its tail call** for the run that covered something and wrote
  nothing — every row already present, so no append reached a writer — along with the stale-label
  withdrawal and the projection restamp, both of which are answers about the run and not about one
  table.
- **The pre-flight is inherited, not remembered**: building the closure reads the licence table, so a
  placeholder refuses before the first append rather than after it.
- **The guard is an equality from both ends.** Nine committing passes now (`civic_citations` stops
  being an exemption), the two closures named as *being* the callback, and a new walk over every
  `append_*` call under `just_dna_enricher` — 11 of them, all 11 unbound before this change and all 11
  bound after.
- **The residual is unchanged and still stated**: two files are two renames, so a table rename failing
  after its callback has returned leaves a licence row for data that never arrived. Conservative, and
  the `OSError` names what landed.
- **One behaviour change beyond the fix, and it is intended**: the pre-flight runs when the closure is
  built, and a drafter builds it unconditionally, so `draft --dry-run` against a module whose
  `licensing.csv` does not load now **refuses** where it used to report. A dry run that hides the
  refusal the real run will make is the worse of the two, and RM231 made the same trade for the same
  reason. Pinned by a test.

Suite 4,639 passed, 29 skipped.

**Filed before it was fixed, and that is the point.** The gap was confirmed and then recorded only as
two exemption reasons in a passing test — honest, and invisible to a release check that reads *no open
RMs, all green*. It went into ROADMAP as an open item in its own commit before any code moved.

## 2026-09-12 — RM231: a licence row is part of its table's commit, in every pass

`just-dna-format` and `just-dna-enricher`, inside the uncut 0.7.0. `alphagenome expression` wrote
12,003 non-commercial rows, then refused to record its licence row on a scaffold's `<<REPLACE>>`
placeholder, and printed `FAILED` (S98) — and the compile gate, keyed on the licence table alone,
then passed the module as unrestricted. Eight passes had the same two-step tail.

- **`layout.atomic_writer(before_commit=…)`** runs a callback after the temp file is fsynced and
  before the rename. Every fact pass now merges its `SourceRow` there, so a refused merge removes the
  temp and a table that fails to serialize never reaches the merge: neither file exists without the
  other. A rename failing after the callback — two files are two renames — raises an `OSError`
  naming what landed.
- **`licensing.require_sources_file`**, the strict read factored out of `merge_sources_file`, runs
  before each pass's fetch, so a placeholder row fails in a second rather than after a whole-gene
  query. The gentle `read_sources_file` for readers is unchanged.
- **A guard** walks every function that records a licence row: eight commit through the seam and
  pre-read the table; five are named exempt with reasons, two of which are the same gap in the
  drafting scaffold, RM228's to close.

Refused: writing the licence row first, because a row for a pass that then contributed nothing is a
false statement in a published artifact. The `if write and result.written` gate is unchanged.

**The release gate, re-run at the cut, found one undeclared manifest field.** `expression_effects` —
the top-level block RM200 added for the tenth derived sidecar — appears (as `null`) on every module
compiled under 0.7.0 and on none under 0.6.6, and the 0.7.0 record did not list it: the block landed
after the round's last sweep. Declared as an addition, and the gate reads `covers the measurement`
again: content_signature 0/15, manifest_fields 15/15, parquet_bytes 14/15, parquet_schema 14/15,
warnings 3/15, `cyp2c9_warfarin_grch37` unmeasured.

## 2026-09-11 — RM230: a leak an exemption hid, a remedy no flag could reach, and a debt that was not owed

**`EuropePmcClient.lookup` leaked all three failure legs** — `httpx.HTTPStatusError`,
`httpx.ConnectError` and `json.JSONDecodeError` — into `enrich_literature`, whose `try:` has only a
`finally:` and no `except`. It was hidden because the contract suite exempted the **class** behind a
note about what one **method** promises: `fulltext` really does withhold correctly, and that sentence
silently covered a sibling nobody had read. Third form of one shape this round — RM208 was a guard
inheriting a roster's exemptions, RM225 a comment outliving the code it described. Removing it also
showed `covered` was keyed on the module and could not express "one class here is covered, two are
not".

**`check-identifiers` gains `--use`.** PGS rows were built with `declared_use="unstated"`, hardcoded,
and the `academic_research_only` class is `commercial_use=False` at the `annotation` layer — exactly
where the compile gate reads. So the compile refused and told the operator to *"re-run the enricher
with a declared use (`--use non-commercial`)"*, a flag that did not exist, on a file
`merge_sources_csv` will never clobber. The audit left "is any live score in that class" undetermined,
so it was measured: **6 of the first 250 Catalog scores**, PGS000013–PGS000017 among them. Reachable,
not latent.

**And a debt disproved by writing its test first.** RM228 recorded that `clinvar_draft` and
`pubmind_draft` write their licence row unconditionally. They do not — both return early at "nothing
matched" *before* the write. The test that would have proved the bug passes unchanged, so it is kept
as a pin on the early return, which is the thing actually holding the rule and which nothing else
asserted.

**[DRAFTING_MATURITY.md](DRAFTING_MATURITY.md)** is new: the post-RM228 read on what drafting still
needs to be a mechanism rather than seven grassroots implementations, written after the migration
because four of its findings were invisible until the copies sat side by side.

## 2026-09-11 — RM228: drafting stops being seven grassroots implementations of one mechanism

Seven `*_draft.py` providers turn a snapshot into authored rows, and they grew one at a time. By 0.7
each carried its own copy of the same four decisions and the copies had drifted: `clinpgx_draft` and
`pgx_draft` recorded a release label and **never withdrew a stale one**, so a module widened from a
newer snapshot kept a licence row naming the older release; `pubmind_draft` imported
`clinvar_draft._MATCH_ON` across modules; `civic_draft` branched on pydantic's rendered error text;
and `DRAFT_PROJECTIONS` was a hand-kept copy of the drafters' own `match_on`, its comment pointing at
`clinvar_draft._MATCH_ON` by name.

**The obvious repair was refuted by measuring it.** Four providers restated the model's skip rule and
two derived it, so migrating everyone onto the derived one is the instinct — and it is wrong.
`authoring_requirements("variants.csv")` answers `any_of: [['rsid'], ['chrom','start']]`, which cannot
express `VariantRow`'s third clause, *`ref`/`alts` require `chrom` and `start`*. The derived
implementation therefore accepts `{"rsid": "rs1", "alts": "G"}` — a partial coordinate the model and a
compile both refuse. Constructing the model is the only complete oracle, and it deletes the message
parsing for free.

A new `drafting.py` splits the **derived** model requirement from a **declared** source precondition
that carries its reason as a field. That distinction is what makes `mitomap_draft`'s `clin_sig` clause
legible: it gates identity on a column the model does not require, and it is *correct* — a
`rated_miss` carries one by construction — but the reason lived three lines away in a comment, so a
real constraint and a misread read identically. This item predicted mitomap would be its one
behaviour change; it was not.

The import cycle the refactor hit was the diagnosis rather than an obstacle: `draft_digest`,
`stamp_draft_digest` and `drafted_unchanged` had been drafting code sitting in `provenance.py`, a
boundary only holdable while the registry was a copy. Two guards — registry equality and an AST walk —
fail on all seven providers pre-migration. Enricher suite: 2108 passed, 25 skipped.

## 2026-09-11 — RM229: a cache lane declares its size, and a derived lane prices its parents

`just-dna-enricher` only, inside the uncut 0.7.0. A first-run offer had to `du` a provisioned box to
price a lane (S97), because `CacheLane` said everything about whether and how and nothing about how
much. `approx_mb` is now on every lane — an order of magnitude in whole megabytes, measured
2026-09-11 and rounded up, `None` legal and meaning unmeasured — with a test that re-measures it
against every snapshot the running machine holds, so a stale number fails a suite instead of a
consumer. `LaneStatus.size_bytes` measures a present lane and `cache status` prints it.
`provisioning_closure(lane)` walks `parents` transitively in registry order: `mitomap_miss` is under
a megabyte and its closure is a ClinVar download, which is what a blank box actually pays.

## 2026-09-11 — RM224: either spelling of a sidecar is a key

`just-dna-format` only, inside the uncut 0.7.0. `layout.SIDECAR_SPELLINGS` is keyed on the table
key — `sources.csv`, the spelling the parquet and the manifest keep — and the preferred filename was
not a key, so `sidecar_spellings("licensing.csv")` answered a one-tuple and `sidecar_write_path`
created the preferred copy beside a deprecated one: the collision it documents itself as preventing,
reached by a consumer holding a tar member named `derived/licensing.csv` (S96). `sidecar_key(name)`
reads the map backwards, derived from it, and `sidecar_spellings` normalises through it, so every
helper answers the same for either spelling. Nothing is refused, nothing added or removed; a test
walks the map. AGENT_NOTES `@sidecar-name-and-place` carries the read-side lesson: a helper whose
wrong answer is a plausible path fails quietly in both directions.

## 2026-09-11 — RM207–RM227, a second and blind derivation of the docs found in the code

**The docs were re-derived from the code by three agents that had never read them**, one per tier, in
worktrees with `docs/` and `CLAUDE.md` deleted — the method is now written down as
[BLIND_REDERIVATION.md](BLIND_REDERIVATION.md) rather than living as its first output's preamble. The
maintained references gained what they were missing (twenty-six modules, a check row, an AlphaGenome
section, the eighteen-source licence roster, all with walking tests). What follows is the other half:
**RM207–RM227**, eighteen shipped and two filed for 1.0 — places where the code was wrong, or
where a registry had a hand-kept copy of itself, each reproduced or measured before it was repaired.

**RM225 — four stale claims a reader acts on, and one had drifted three times.** The schema tier's
long-tail candidates, walked item by item instead of batch-closed. `actionability` is a **closed**
vocabulary and three separate places said otherwise: `vocab.py`'s comment ("the field is not built
yet"), `base.vocabulary`'s own docstring listing it among the open sets — inside the helper that
defines what `closed` means — and an earlier `reference.py` incident. The constant's name carried it
too, so `ACTIONABILITY_SEED` is now `VALID_ACTIONABILITY` with the old name a working alias.
`CANONICAL_MT_REFERENCE_SEQUENCES` looked like dead code and is not: it is correctly unenforced (an
allow-list would refuse future refs), but the refusal beside it spelled `NC_012920.1` as a literal,
so the set had one job and was not doing it. A `pgx.py` comment named `StudyRow.chrom` as validated
at two sites, and it has no validator. And `is_multi_valued_number`'s docstring promised a tri-state
its signature cannot express — checked every caller first: there is one, it gates whether to *raise*
a warning, so `False` on unknown **is** the withhold. The deliverable is the guard, which measures
each vocabulary's closedness against its validator and walks the constant names out of
`base.vocabulary`'s docstring; run against the pre-fix text it reports the third instance, the one no
tool could catch because only the prose was wrong.

**RM226 and RM227 filed for 1.0.** RM226 collects three warts the code declares in its own comments
and no tracker held — the grandfathered `content_signature` asymmetry, the hardcoded
`likely_pathogenic`/`likely_benign`, and `_freeze_identity`'s build-blind key — so the 1.0 cleanup has
a list rather than a grep. RM227 is RM215's other half: `derive_variant_key`'s coordinate fallback
still does not fold allele case, which splits joins rather than dedup and moves a stored cell.

**RM215 — one heterozygote had four content identities.** `ALLELE_PATTERN` carries `re.IGNORECASE`, so
a lowercase allele is legal, and the cell is stored verbatim — so `A/G`, `a/G`, `A/g` and `a/g` are one
genotype that hashed four different ways, which for a content-dedup key is the wrong answer.
`content_signature` now upper-cases a cell whose grammar is case-insensitive, and the four collapse to
the value every existing module already had. **This was filed for 1.0 and the filing was wrong**: it
sized the change by citing RM81, a parquet *retype*, where folding at hash time retypes nothing, leaves
the authored cell untouched and leaves the round trip alone. That is P3's *corrected derivation*, which
may ship in any release but never silently — and RM36 is the precedent in this very function, having
made `genome_build` feed the hash back in 0.5. The fold is driven by a marker over the four columns
whose validator is that grammar, found by probing all 57 models rather than grepping for "allele";
`ref`/`alts` are excluded because they are not grammar-checked at all. Measured across the corpus: 536
such cells, none lowercase, so no published signature moves. The `variant_key` coordinate fallback
still splits on case (`1:100:a:g,t`) and is surfaced rather than fixed, since that one moves a stored
cell.

**RM223 — the upgrade guide was the one maintained doc nothing walked.** A consumer measured four of
`INTEGRATION_0_7.md`'s numbers against the installed packages and found all four wrong: 22 parquets
where `ARTIFACT_PARQUETS` holds 23, 72 and then 71 warning codes where the vocabulary holds 73, and 31
models where the authoring reference renders 32. Three had moved when the AlphaGenome round landed
`expression_effects` after the numbers were taken. The document's own § 8 forbids exactly this and §§
2.2 and 2.3 already said to derive from the constants, so the repair is the guard rather than the four
words — the counted-prose test walked `SCHEMAS.md` and `COMPILER.md` and stopped. The document now
states no registry size at all, and a new guard refuses the shape.

**RM207 — the refusal that is fatal in both modes was asked of the wrong key, on the wrong side.**
`resolve_from_table` walked the *post-expansion* rows and looked each one's `variant_key` up in a table
keyed by the key the author wrote. Those strings are equal for a row the fill merely completes and
different for a row the table expands — the expansion mints the locus's `ga4gh:VA.…` id — so a module
carrying a **withdrawn** rsID on an expanded variant compiled clean, `success=True`. And the check
existed only inside `resolve_from_table`, which only `compile_module` calls, so where it did fire
`validate` was green in both modes and a plain `compile` refused: the `@validate-refuses-all` sequence.
Both reproduced on `reference_examples/hfe_hemochromatosis` with one column changed. The predicates are
shared now; the published `resolution: ` / `strict resolution: ` prefixes are unchanged, because that
text is API.

**RM208 — two clients put the translation inside the retry, so one never retried and one never
translated.** `CrossrefClient.exists` caught `httpx.HTTPError`, the **superclass** of both types its own
`@retry` matched, and turned a `ConnectError` into a withhold before tenacity could see it: **one**
upstream request measured where `attempt_floor(3)` asked for three, and the knob a deployment is meant
to raise moved nothing. `GwasCatalogClient` had the mirror image — the transport leg re-raised bare for
the decorator and nothing translated it once the attempts ran out, so `associations_for` raised a raw
`httpx.ConnectError` while its own docstring said "Both legs are translated". Both got the
`_request`/`_get` split every other client in the tier already had.

The guard walks the **package**, not the roster: both clients sat in the contract suite's `exempt` set,
and a guard that iterates a roster inherits its exemptions — the RM101 blind spot one file over. GWAS's
exemption is removed rather than re-argued.

**RM209 — the publish half walked the root-file registry and the pull half did not.** `upload.py` walks
`locations.SNAPSHOT_ROOT_FILENAMES`; `download._provision_snapshot` iterated a hand-kept
`(release.json, LICENSE.txt)` pair. So RM198's `avi_knots.parquet` was published and never pulled — and
since the AVI lane stores no `PHRED`, a pulled lane held scores nobody can rank and `alphagenome check`
refuses it. Two docstrings over that code said the registry was walked; they described the design, and
the copy beside it was what ran.

**RM210 — one finding, two counts.** `_cross_check_literature` runs on both sides and every message
it builds embeds a count; the pre-flight was handed the tables as loaded and the compile the tables
after the symbolic drop. `pharm_variants.csv` is both droppable and a citation site, so a row that is
both made the two sentences differ by a number — and a dedup that compares strings kept both. One
manifest carried "1 citation(s) … ['99999999']" beside "2 citation(s) … ['29165669', '99999999']" with
`warnings_summary: {literature_row_uncited: 2}` for one finding. The repair is to make the inputs
agree rather than to stop re-running: the post-drop view was already computed three lines earlier.

**RM211 — `@parity-by-check`, on the sibling RM93 left behind.** `_check_gene_metrics_arithmetic` is
the exact structural analogue of the check RM93 moved into the pre-flight, and stayed compile-only for
two releases, so a module whose `oe_lof` disagreed with `obs_lof / exp_lof` passed a green `validate`
and warned at compile. Four checks moved — the arithmetic one, the two **gene**-keyed orphan checks
(`gene` is authored and nothing fills it), and the declared-licence check. **Five deliberately did
not**, and that is recorded rather than left implicit: four are keyed on position or `variant_key`, so
asking them before resolution would report every rsID-only row as an orphan, and `_source_checks`
needs a set that is complete only after the last sidecar is read.

**RM212 — the AlphaGenome key in a `.env` was invisible to the two paths that read it.**
`@credential-where-read` has two clauses and only the first was kept: `expression._connect` — the one
function whose docstring cites the rule — read `os.environ` without `load_env()`, and nothing else on
`alphagenome expression`'s path loads a `.env`. So the pass refused with *is not set* while the key sat
in the working directory. `cli._atlas_client_or_none` had the same gap, failing quietly into the knot
interval. Both refusals now carry `missing_credential_reason`, because `export VAR=` is strictly
stronger than never setting it and "not set" sent an operator to the wrong fix. Same incident as the
PharmVar lane's, whose comment already says a pre-check answering differently from the code it guards
is worse than no pre-check.

**RM213 — `merge_key` collapsed silently on an empty key.** Its docstring says a silent `()` would
merge every row into one; it raised for a model declaring **no** key and returned `()` for one
declaring an **empty** key, which is `MeasureBinRow`'s base-class default. Latent — the table is
authored and every subclass overrides — and fixed because the next kind to inherit the default would
find the collapse in a merge pass instead.

**RM214 — the allele grammar is case-insensitive and the sort beside it was ASCII**, which orders every
uppercase letter before every lowercase one. So `A/g` validated and `a/G` did not: one unordered pair,
two answers. Sorted on `str.casefold`, stably, so every previously-valid value still validates —
a loosening, minor-legal. **RM215 is the half it leaves open** and is filed for 1.0: the cell is stored
verbatim, so those two spellings still hash to two `content_signature`s, and normalizing allele case
moves an identity key.

**RM216 + RM217 — the superset sweep the round owed.** Take each `*_FROM_CODE.md`, pull every
backticked identifier, keep the ones the package defines at top level, grep them against the
maintained doc: **341 real surfaces absent** across the three tiers. Most are legitimately delegated —
per-field and per-column names belong in the dated snapshot, not in a hand-kept table that loses one
(`@fieldnames-from-model`). Two classes are not.

`ENRICHER.md`'s exception-contract § carried a ten-row table against a tier defining **83 error
classes**, 51 of them named nowhere — in a section titled *what a caller catches*. The complete roster
is now grouped by what raises them, because the groups are the contract, with the narrowing column
asserted to be a real subclass ladder (`except` order is load-bearing). And eight of `vocab`'s 29
vocabularies were missing from `SCHEMAS.md`, two of them from every maintained file; the roster there
carries count, openness and purpose but deliberately not members.

**RM218–RM221 — the long tail, and what it says about where drift lives.** The round's second pass
worked through the candidates the snapshots recorded but nobody had verified. Four more items came
out of it, and three of the four are the *same defect class one layer out from where the rule is
written down*:

- **RM218** — `test_counted_prose.py` enforces "no number beside a registry" for `docs/` and stops
  there; `compiler.py`'s own module docstring said "twelve" against 23 parquets and `_vrs_gap_reason`
  said "six reasons" against 8 arms. Neither number was re-counted: both sentences state the rule, and
  the guard asserts what each stood in for — for the reasons, that the arms are **pairwise distinct**,
  which a count never checked. A 15-name `issubset` **floor** over a 39-column schema became an
  equality, and `validate_spec`'s docstring stopped claiming `strict` "changes severity only".
- **RM219** — `download.py` documents that every fetch stages through `.part`, and one of its own
  fetches did not, so a repo publishing no `release.json` got a **0-byte** one. That converts *nobody
  said* into *the description is corrupt*.
- **RM220** — `--offline` had two readings and `expression` had the wrong one for a **licence-gated**
  source, so an injected client fetched under a flag documented as making no egress. The axis the two
  readings differ on is now written down; `gwas` keeps its behaviour, deliberately, because the GWAS
  Catalog is ungated.
- **RM221** — Rich ate `[atlas]` and `[dev]` out of three help texts, the extra's size disagreed
  across five places, "vendored" survived RM196 in two, and `VALID_VERIFICATION_CHECKS` said `enrich`
  writes "six" against eight.
- **RM222** — the CIViC drafter wrote a licence row on a run that drafted **nothing** (the rule was a
  comment above a gate that only checked `dry_run`), and the row carried no `dataset` because
  `record_source_terms` had no parameter for one — so a CIViC-drafted module sat **outside** the
  currency check `--verify-datasets` runs.

**What the round says about itself.** All three are shapes this repository had already written a rule
against — a hand-kept list beside a derivable one, a check on one side of the validate/compile pair, a
translation on the wrong side of a retry. That is the same finding the 2026-08-18 round produced with
RM93–RM100, and it is the argument for the method rather than for any of the fixes: reading a reference
against its code confirms sentences, deriving it again asks which of two documents is wrong.

## 2026-09-11 — the axis the AVI artifact threw away, as the tenth derived-fact sidecar

**RM194 + RM200 shipped together, because they were always one build.** `expression_effects.csv` →
`expression_effects.parquet`: one row per `(variant, gene)` saying which way a variant moves that
gene's predicted expression, how many of AlphaGenome's 371 tissue tracks agree, and how far the
variant sits from the gene. Filled by a new `just-dna-enricher alphagenome expression`.

**The design question RM200 could not settle dissolved rather than being decided.** It asked whether
non-commercial Atlas Output may become a *stored* value at all, given RM193's position that it enters
as a finding and never as one. The answer is a third route: a **derived sidecar**, which honours that
rule literally — nothing here is authored, nothing enters `content_signature`, and the compile gate
still reads `sources.csv` and nothing else — while carrying the per-gene direction a finding would
have had to flatten into prose. Half cost under Principle 9 rather than full.

**One scorer of twenty-two, and the other twenty-one are a measured refusal.** `RNA_SEQ` is the only
one with a gene axis, the only one whose disagreement across tracks is meaningful rather than flat,
and the only one that attributes its own claim to a gene. `CAGE`'s top-5 of 546 tracks carry 2–7% of
the effect and the concentration runs *backwards* to effect size; `CHIP_TF`'s leading factor is
whichever TF happens to be measured once.

**`distance_to_gene` is the column that makes the table usable, and null is one of its values.**
Distal scores run ~10× lower than scores at the gene, so a flat `--min-score` keeps only the proximal
rows while looking like it filtered on effect — the failure RM194 exists to prevent. The distance
comes from the MANE lane, and a deployment without it records the absence rather than an interval
edge; the manifest publishes `without_distance` so a whole table of them is visible before a join.

**What the schema gained:** `ExpressionEffectRow`, `expression_effect_signature`, a
`manifest.expression_effects` block, an `overrides.csv` target keyed `(variant_key, gene)`, and the
`expression_effect` source layer. `alphagenome_atlas` is a second source name because one
`(source, layer)` key cannot carry two licence classes — the AVI artifact is Permissive Use while
this scorer's output is non-commercial, and that one is **documented** rather than read off a page.

**Three bugs only real execution could find**, each one a case where every offline fixture agreed with
the code that built it: the Atlas wants `chr22` on the wire where a module stores `22`; a snapshot's
`summary.parquet` lives under `data/` rather than at its root; and a lane *directory* existing is not
the same as a lane being built. The first is now fixed by the client owning the spelling, as it
already owns the 0-based/1-based conversion.

Verified end to end against the live service and a real MANE lane: 303 rows compiled into a module,
`compile → reverse → compile` byte-identical with `artifact.digest`, `content_signature` and
`expression_effect_signature` all stable.

## 2026-09-11 — the registry's field notes: five things a caching proxy had to work around

`just-dna-enricher` only, inside the uncut 0.7.0. just-dna-registry filed S91–S95 while building its
0.25 caching-proxy surface over this package — `GET /caches`, a hosted `lookup_*`, egress metering —
and none of the five blocked them. Four shipped the same day; the fifth is an idea, filed as one.

- **RM204 — the status half of the cache registry is a function** (S91). `caches.lane_status()`
  returns one `LaneStatus` per lane and `cache status` renders it, so a consumer serving the same
  answer stops re-deriving the loop. A third state, **`occupied`** — the place the lane looks is
  non-empty and holds no snapshot, the target `prepare` refuses — used to print as `absent`, which
  sends an operator to run a pull that will decline. `looked_in` names which directory the verdict is
  about, because status reads the override and `prepare`'s refusal reads the default.
- **RM206 — `LookupClients` has one lazy path** (S92). `ensure(name, factory)` builds a client under
  the bundle's lock on first use and keeps it; six legs had been building a per-request client and
  closing it, discarding exactly the pacing state the bundle exists to keep, and two assigned back
  without a lock. `close()` walks the derived `CLIENT_FIELDS`; a `lookup_*` call given no bundle closes
  the one it built. The CPIC half stays consumer-side: `draft_gene(client=)` already shares pacing.
- **RM205 — the hint payload names lanes, not paths** (S93). `VariantHint.checked` holds labels only,
  the unreadable-snapshot finding interpolates the label, and the new `VariantHint.snapshots` (label →
  path, every snapshot opened or tried) is the one field carrying a filesystem path — drop it and
  audit nothing else.
- **RM203 — `PacingGate.spent`** (S95). Admissions so far, one per `wait()` that returned, which is
  one upstream *attempt* because the clients wait inside their retry loop. A host meters egress from it
  instead of charging by request shape.
- **S94, a resolver rung that consults a configured peer**, is in ROADMAP's 0.7 idea-book, not an
  `RMn`: the consumer called it a suggestion and had not designed it, and the one thing the entry keeps
  is the gate — a peer serving answers from a licence-gated snapshot is neither a fetch nor a read of
  an operator-built snapshot, and the licence table has no row shape for it (RM27's undesigned axis).

All four shipped items are additive on the enricher: new fields, a new function, a derived tuple,
one new rendered line beside two byte-identical ones. One value changed on a read field — `checked`
members that were paths are lane names now — which is what the reporter asked for and what the live
leg's `ensembl-rest` had already set the pattern for.

## 2026-09-11 — RM201: a declared correction now says which modules it can reach

`just-dna-format` only, inside the uncut 0.7.0. A registry adopting `needs_recompile` for its
re-publish sweep reported (S90) that a correction declared for `gene_metrics.parquet` re-published every
module in its catalogue, because nothing in `DeclaredChange` could say the change reaches only modules
carrying that block — and it refused, correctly, to read the rule out of `target`'s first segment,
since that is a consumer re-deriving our grammar from a field's spelling.

- **`DeclaredChange.requires`** — an optional tuple of dotted manifest paths a module must carry
  non-null for the change to apply, a *necessary* condition rather than the exact reach. `()` means
  every module and `None` means unstated; the three scoped corrections in the 0.7.0 record now carry
  `("gene_validity",)` (RM108) and `("gene_metrics",)` (RM110), and RM121's `stats.genes` pair stays
  `None` on purpose, because every module carries the field and presence cannot spell "the modules whose
  lead table named no gene".
- **The predicate is ours.** `DeclaredChange.reaches(manifest)` is three-valued — `False` is the only
  answer a consumer acts on — over the pydantic manifest or the mapping `json.load` returns alike
  (`manifest_carries` is the walk); `RecompileAnswer.declared_for(manifest)` keeps everything but a
  certain miss, so an unstated reach costs a version number rather than a wrong value left standing.
- **Forced, not defaulted.** A test asserts as an equality which shipped corrections leave `requires`
  unstated, so a future correction added without deciding its reach fails in the suite. Every required
  path is walked against the manifest models, the same way `manifest_fields` already is.

Additive: a new optional field on a package-level record, minor-legal, and a consumer that ignores it
keeps the behaviour it has. Docs: SCHEMAS § The release record, INTEGRATION_0_7 § 2.8.

## 2026-09-11 — RM200: the API has expression direction, and the scorer that looked most useful does not survive being measured

The shipped AVI artifact is one number per variant with the sign discarded. The Atlas serves
twenty-two scorers, and nobody had asked which of the other twenty-one a module could take. Measured
against the live service.

**A correction to our own probe first.** ALPHAGENOME_ATLAS.md § 4.7 concludes *"there is no
expression direction anywhere in the model"*. That is true of the **AVI aggregate**, whose eighteen
features are all `MAX_ABS_*`, and **false of the API**: eight scorers report `is_signed=True`,
`RNA_SEQ` among them. AVI throws the sign away; the others never had it thrown away.

**`RNA_SEQ` is the one to adopt, and the reason is structural.** It is the **only scorer with a gene
axis** — its shape is `(genes, tracks)` and the gene count varies with the window, 61 at one variant
and 48 at another, against `(1, N)` for all twenty others. So AlphaGenome makes the gene attribution
itself, which is exactly what `@gene-map-is-another-sources-attribution` demands: a gene claim comes
from a source's own per-record attribution, never from a span the caller drew. Signed, 371 tissue
tracks, 22,631 values at one variant — expression, per gene, per tissue, with direction.

**`CHIP_TF` was the most promising candidate and it is refused.** All 1,617 tracks carry a real
transcription factor code, so "this variant disrupts CTCF binding" looks sayable. Aggregated by TF
over 751 factors, the top three carry **1–3% of the mass**, the concentration **does not track effect
size** — the `PHRED` 84 variant is no more concentrated than the `PHRED` 1 one — and every leading
factor is a **singleton track**, so the "top TF" is whichever one happens to be measured once.
Naming a TF from that would publish a sampling artefact as a mechanism.

**And `*_ACTIVE` is not what its name suggests**, which is the finding worth keeping. It is an
activity **level**, not a variant effect: raw assay units, barely moved by swapping the ALT. So it
does not describe the variant, it describes **the locus** — "this position sits in open chromatin in
these cell types", which is a claim the format holds nothing like today. Every track carries a
`nonzero_mean`, so a level normalises to fold-over-typical; without that a raw 31 and a raw 0.7 are
incomparable, which is why a first pass found all 167 tracks "above threshold" everywhere.

Filed with what still has to be decided: what one authored cell would record, whether this is a check
or a column, and that `CAGE` — 546/546 tracks negative at the extreme variant, the only signal so far
that looked like a claim — has **not** been put to the same test and should be before anyone believes
it. All of it is non-commercial Output and needs the second source name `alphagenome_atlas`.

## 2026-09-10 — RM197 and RM199: the ALT column a proof removed, and the description a publish sends last

**RM197 — wide by position.** The AVI lane stores one row per locus with three ALT-score columns and
**no `alt` column at all**: `chrom, pos, ref, alt0, alt1, alt2`. **3.371 B/row against 3.882**, so
29.7 GB rather than 34.2 — taken now because RM198 publishes the lane, and transfer size binds where
local disk never did.

The column disappears because of a **proof**, not an assumption. Which base each column means is
`{A,C,G,T} − ref` ascending, a function of `ref` alone, so nothing travels beside the data — and that
is only well-defined if every locus really carries all three. Measured over the whole corpus first:
across 24 contigs and 8,812,917,339 rows, `rows == 3 × 2,937,639,113 positions` exactly, `pos`
sorted, `alt` strictly ascending within a position, no `alt` equal to `ref`. Three *distinct
non-ref* bases must be all three. Zero violations.

Two earlier attempts at that check were **OOM-killed** — `group_by(pos)` and `n_unique` both hold
billions of keys. Counting boundaries in a sorted column holds nothing and did the genome in 178
seconds; the technique is the transferable part.

**It is not a schema break.** `to_long()` recovers `(chrom, pos, ref, alt, score)` rows from the
stored ones with no lookup table, so RM193's join is unchanged — it converts the handful of rows it
already filtered to. The round trip is tested against the **published source text**, not against
another derivation of the same parquet.

**And the builder re-proves the property on every build**, refusing a locus that breaks it. Padding
a missing ALT with a null would silently redefine what `alt1` means at that locus. That refusal
immediately caught a defect of ours: `_stream_lines` yields whole *lines*, and a locus is three
lines, so a chunk boundary split one — the genome-wide build stopped at `chr1:1196920`, a locus the
file carries in full. Every test passed while that was true, because the 4 MB fixture fits in one
64 MB chunk. The regression test builds the same slice at 64 KB and demands an identical table.

**RM199 — `release.json` goes last.** It is what a puller reads to learn which release it holds, so a
publish that lands the description and then fails leaves a snapshot that *reads as* provisioned and
is not. Payload first, description second, on every path — and the ordering lives in
`SNAPSHOT_ROOT_FILENAMES` rather than in the publisher, so a `--dry-run` prints the plan in the order
the upload sends it.

Above **5 GB** the payload goes through `upload_large_folder`. That is an atomicity choice rather
than a speed one: `upload_folder` is a single commit with no resumption, right at megabytes and
wrong at 32 GB where a failure at 30 GB starts over. The large uploader chunks, retries and resumes,
at the cost of not being atomic — which is why there is a threshold instead of always using it.

A declared retirement on that path is **refused**, naming both rules: RM186 promises the arrival and
the departure are one commit, and the large uploader cannot give one. Doing the deletion quietly in
a separate commit would leave exactly the window RM186 exists to close.

## 2026-09-10 — RM198: the AVI lane joins the cache surfaces, and the publisher nearly dropped the file that makes it usable

With RM195 settled, the AVI lane is publishable, and wiring it into `cache status` / `pull` /
`prepare` / `upload` took three fields — the lane registry means no per-lane branch anywhere. It is
the first lane that is **pullable without being buildable**: this tier may not fetch the gated
88.5 GB source, but the 32 GB re-encoding is Permissive-Use output, so an operator who cannot
download the artifact can still provision the lane. That is the whole reason to publish it.

**The defect wiring it found is the third of its exact shape.** `plan_reference_snapshot` collected
`data/*.parquet`, the sidecar *directories*, and then a **hardcoded pair**: `release.json` and
`LICENSE.txt`. `avi_knots.parquet` is a root-level sibling of `data/` — one small parquet rather than
a directory of them — so it would have been dropped silently. The published snapshot would have
looked complete, every score present and `release.json` valid, and **nothing on the other side could
reconstruct a `PHRED`**, because the artifact deliberately does not store one.

That pair was itself a repair: `LICENSE.txt` is only in it because a share-alike snapshot had already
gone out without the terms it exists to carry. So the names moved to
`locations.SNAPSHOT_ROOT_FILENAMES` and the publisher walks them — the same move `CACHE_LANES` is,
one layer down — and a fourth such file added to a lane and not to the registry now fails a test
rather than a publish.

**Filed rather than improvised: RM199.** `publish_reference_snapshot` uses `upload_folder`, which is
one atomic commit with no resumption, and every lane published so far is at most ~200 MB. The AVI
snapshot is 32 GB over 26 files with a 2.7 GB largest member. `upload_large_folder` is what the Hub
documents for that shape, but it is **not atomic** — and a publish that lands the parquets then fails
before `release.json` leaves a snapshot that looks provisioned and cannot name its release. Commit
ordering is a design decision, not a parameter, so it is written down rather than guessed at.

The dataset repo exists at
[`just-dna-seq/alphagenome_avi`](https://huggingface.co/datasets/just-dna-seq/alphagenome_avi) with a
card and no data. Nothing publishes without an explicit `--publish`.

## 2026-09-10 — RM195 and RM196: a pinned page settles the licence, and the repository stops vendoring somebody else's source

Two of the AlphaGenome round's open items closed the same evening, and both are about what a
repository should carry as evidence.

**RM195 — AVI may be used commercially, and now the repository can show why.** The Additional Terms
define a "Permissive Use Downloadable Artifact" class and grant it commercial use, then delegate
**membership** to a section of the Atlas website. None of the four pinned terms documents named a
single artifact, and that page is a sign-in-gated single-page app. So the most consequential claim
about this source shipped as `commercial_use=None` — unknown is a value, `None` is never `False`, and
unknown commercial terms warn rather than gate.

The maintainer saved the page. It carries its content as **embedded JSON rather than markup**, which
is why every attempt to fetch it had returned navigation chrome, and it says: *"Permissive Use
Downloadable artifacts for commercial and non-commercial use"* → **AVI SNV scores**; *"Downloadable
artifacts for non-commercial use only"* → merged splicing scores and feature importance scores. So
`commercial_use=True`, and it independently confirms why the builder refuses the other two artifacts
by name. The whole page is pinned (7.1 MB → 1.1 MB gzipped) with a greppable extraction; the test
asserts against those bytes rather than a constant.

**`redistribution=True` is a reading, not a clause**, and the entry says whose. Prohibition 1 permits
sharing "indirectly via … open source release", and an openly published snapshot — carrying the Use
restrictions inside it as `LICENSE.txt`, which restriction 3b requires — was read as one. The three
permission axes now rest on three different kinds of ground and `sources.csv` shows only booleans, so
a test records which is documented and which is decided.

**RM196 — `pip install just-dna-enricher[atlas]` used to install two packages and then fail to
import.** The protos lived in `docs/`, the bindings were git-ignored, and neither reaches a wheel.

What shipped is not "commit the generated code" or "vendor harder": **the repository now carries a
pin rather than a copy.** A commit id and a sha256 per file; `atlas_protos.fetch_protos()` downloads
from `google-deepmind/alphagenome` and refuses anything that does not match; `enricher/hatch_build.py`
runs that and `protoc` at build time. Both trees are git-ignored and deliberately **not**
build-ignored, so the sdist and wheel carry the files while the history does not. A commit id proves
what git had; a digest proves what arrived.

Only the enricher moved to hatchling — **build backends are declared per package**, so
`just-dna-format` and `just-dna-compiler` are untouched. `hatch-protobuf` was measured and cannot do
the job: it has no import rewriting, and that rewrite is what stops the generated package being
named `alphagenome` and shadowing the real wheel.

Three things only the real build found: upstream's Apache-2.0 `LICENSE` is at the **repository
root**, not beside the protos; hatchling globs `LICEN[CS]E*` for the *package's own* licence
metadata, so a fetched `LICENSE` was added twice and mis-advertised as ours; and `force_include`
duplicates files that live inside the declared package, where `artifacts` is the right mechanism.
Verified from a clean venv: installs with `grpcio` and `protobuf` alone, imports, and
`find_spec("alphagenome")` is `None`.

`docs/vendor/` keeps the terms documents and the download page, and its README now says why — those
are **evidence about licensing**, which should be frozen in the repository. Upstream's source code is
the opposite kind of file.

## 2026-09-10 — the AVI lane built genome-wide: 8.8 billion rows, 34.3 GB, and two defects only the real thing found

`just-dna-enricher alphagenome build` has now been run over the whole artifact. 88.5 GB of tabix TSV
becomes **34,291,319,173 bytes over 24 parquets — 3.891 B/row — in 85 minutes** on twelve streams.

**Every published number cross-checks against a measurement taken independently:** 8,812,917,339
rows and 672,931 genuine zeros against the probe's own counts, 49.30% negative against its §1.4, and
**41,474 knots against a table a different session built from a different pass over the same bytes**
— compared knot by knot, not by count, with zero raw values in one and not the other, zero `n`
disagreements and zero `phred_lo` disagreements. Exactly one knot straddles any integer `PHRED`
threshold from 1 to 50: `0.00076`, 676,356 rows, spanning 2.99961 to 3.00027.

**Two defects the real artifact found that no fixture could**, and both are the same shape — a thing
that is correct at every size a test can reach and wrong at the size that matters.

`pl.len()` is `UInt32`. Every contig fits it — chr2, the largest, is 721 M rows — and the corpus
does not, so summing the per-contig knot tables wrapped 8,812,917,339 to **222,982,747**, which is
`− 2·2³²` exactly. Nothing else in the pass would have noticed: the parquets were right, the
per-contig counts were right, and the curve would have looked plausible while describing a fortieth
of the data. The reconciliation check that requires `sum(n)` to equal the rows written is what
caught it, 65 minutes in.

And `alphagenome check` joined the module's variants against the snapshot *before* filtering it.
On a fixture that is merely inelegant; on 34 GB it was fatal — the first smoke test was killed by
the OOM killer on a module with twelve variants. It now picks parquets by contig from the filename
and filters `pos` inside the scan, where parquet's row-group statistics skip almost everything
before a row is decoded. The same query takes **4 seconds**.

A third, smaller and caught in the same run: the check's `subjects` was `decided + unanswered`, and
a variant whose knot straddles the threshold is legitimately in both — so a three-variant module
published a denominator of four.

Per-contig knot aggregates are now parked until the merge succeeds. They are built from `PHRED`,
which the artifact deliberately does not store, so they cannot be recovered from the finished
snapshot — which is why the overflow cost a full re-read rather than a retry.

## 2026-09-10 — the artifact is 34.2 GB, and the 43 GB was the tape measure

A correction to the RM191 entries below, and the reason it gets its own heading is that the mistake
generalises further than the number does.

The first genome-wide build measured **4.878 B/row → 43.0 GB**, against the 34.4 GB the design had
projected. That went into RM191's history entry, into a new RM197, and into a sentence saying the
design's figure "reproduces in neither layout". **All of it was wrong, and the defect was in the
thing doing the measuring.**

The builder assembled each contig with `scan_parquet(...).sink_parquet(...)` — the memory-cheap way
to concatenate — which fragments the result into one arrow chunk per morsel: **1,432 of them for
chr22**. Parquet writes at least one row group per chunk, and a sorted `pos` column only
delta-encodes *within* a row group. Varying nothing else on the same frame:

| arrow chunks | B/row | genome-wide | `pos` alone |
| ---: | ---: | ---: | ---: |
| 1–64 | 3.871 | 34.1 GB | 1.249 |
| 128 | 3.904 | 34.4 GB | — |
| **1,432** | **4.892** | **43.1 GB** | **2.067** |

Assembly now reads the chunk files in bounded groups, rechunks each group — one small copy at a
time, rather than a 14 GB rechunk of chr1 for no gain — and the same contig writes at **3.882 B/row,
34.2 GB**.

**Two things worth carrying out of it.** Setting `row_group_size` explicitly is *worse at every
value tried* (4.7–5.1 B/row against 3.88): the default adaptive sizing is what responds to the data,
so the obvious knob moves it the wrong way. And what actually governs is **rows per chunk, not chunk
count** — measured on two different slices, the cliff sits near twenty-odd thousand rows per chunk
either way, so a cap expressed in chunks is data-dependent. The builder carries both.

The lesson is the one this round keeps finding, pointed the other way: a measurement disagreed with
a document, the document was assumed wrong, and **the disagreement was in the instrument**.

## 2026-09-10 — the Atlas interval RPC works hand-built, and the reason it looked broken was one enum

`AtlasClient.score_interval` lands, which is the half of the client RM192 deferred and the thing
RM194 was waiting on. It is worth its own entry because what it cost was not what anyone expected.

The blueprint recorded the interval RPC as unreachable from a hand-built client, needing "an
`x-goog-fieldmask` header and 32 bp chunking". Measured against the live service:

- **The field mask is optional.** The same interval answers identically without it — asserted as
  equality of the two answers, not as "both calls succeeded".
- **32 bp chunking is not a requirement.** A 128 bp interval answers in one call; the SDK's 32 bp
  sub-intervals are how it parallelises, not what the protocol demands.
- **`Interval.strand` was the whole thing.** The `Strand` enum has **no zero member** —
  `STRAND_UNSPECIFIED = 0` is the proto3 default — so an `Interval` that omits `strand` goes on the
  wire carrying a value the server rejects, and it rejects it as a bare `INVALID_ARGUMENT: Request
  contains an invalid argument.` naming no field at all.
- **A filter is effectively required**, which is a size limit rather than a rule: unfiltered, 32 bp
  comes back as a **43 MB** message against a 4 MB receive default.

**And an upstream bug, in the pagination.** The server returns a `next_page_token` on an
*exactly-full final page*, and following it fails. A 1,000 bp interval — 3,000 variants, a short last
page — correctly omits the token; 1,024 bp is 3,072, exactly six pages of 512, and page six carries
one whose seventh request 400s. AIP-158 says an omitted token means there are no further pages, so a
client that believes the token crashes on precisely the interval widths that divide evenly. The SDK's
loop has the same shape and never trips it, because 32 bp cannot fill a page. `score_interval`
follows the token *and* stops once the interval it asked for is covered, with an offline test that
reproduces the lying token so this cannot come back as a live-only surprise.

`Interval.start` is **0-based** while `Variant.position` next door is the 1-based VCF one, so the
conversion happens at that boundary and callers of this module pass VCF positions throughout.

## 2026-09-10 — RM193: the Atlas as a resolver, and a check that refuses to run unbounded

`just-dna-enricher alphagenome check <spec>` cross-checks a module's variants against AlphaGenome's
AVI scores. It reports and never repairs, and it exists for the three questions the nine-billion-row
snapshot on your own disk provably **cannot** answer.

**Most of it is offline, by design rather than as a fallback.** Without `--threshold` there is no
question the local artifact cannot settle, so nothing is asked. With one, the knot table names the
candidate set — the variants whose printed score spans a `PHRED` interval containing the cut — from
**466 KB, before a single request is spent**. `threshold_is_safe()` answers the prior question for
the same 466 KB, and genome-wide it is yes at every integer threshold from 1 to 50 except 3.

**The check refuses to run unbounded.** Rebuilding the `PHRED` column by RPC is 272 days and ~92
million requests at the measured rate, so a caller whose candidate set exceeds `--refinement-cap`
gets a refusal that costs zero calls and names the cheaper answer they already hold.

**Three states, kept apart, and none of them a zero.** A `REF` that disagrees with GRCh38 becomes a
finding **carrying the base the server named** — the one thing a local lookup cannot produce, since
a file simply misses and a miss looks like an uncovered position. An indel, or a quantile that
saturated off the top of the `float32` scale, is recorded as *no answer exists*. A transport failure
is recorded as *could not ask* and deliberately produces **no finding at all**: a bad minute at
Google is not a claim about the caller's data. `--offline` gives the same third state rather than a
silent skip.

It emits its own `variant_impact_agreement` check rather than a second `reference_allele`. The Atlas
answers the `REF` question too, but that check belongs to `enrich` and compares against the reference
*sequence* — letting an Atlas outage write a skip against it would make one registry's availability
speak for another's question.

**A bug worth naming, because it was silent.** `VariantRow` normalizes `chrom` and stores `22`;
AlphaGenome ships `chr22`. Joining one onto the other matched nothing and raised nothing — every
variant came back as "absent from the snapshot", which reads exactly like an artifact that does not
cover them. Caught only because the test asserted a positive count rather than the absence of a
crash. The conversion now happens at the boundary, and a test asserts both spellings give the *same*
answer rather than that neither is empty.

**The `[atlas]` extra stays optional**, and a subprocess test with `grpc` blocked proves it: the
offline half of this check, and the whole CLI, must not acquire a 19 MB dependency by the back door.

## 2026-09-10 — RM191: AlphaGenome's AVI scores as a cache lane, and a 466 KB curve instead of a 24.7 GB column

`just-dna-enricher alphagenome build --input <the file you downloaded>` re-encodes AlphaGenome's
Variant Impact scores — 8,812,917,339 SNVs — into a fifteenth cache lane.

**It never downloads, and that is not the usual inject-only rule.** This is the network tier, so it
is allowed to fetch; the reason it does not is that the artifact sits behind a sign-in whose
eligibility clause bars *classes of holder* rather than classes of use. So `--input` is required and
there is no default URL: acquisition is the operator's act under their own acceptance.

**`PHRED` is not stored.** Measured over every row, `PHRED ≥ p` keeps `10^(-p/10)` of the corpus to
four significant figures across four decades — it is an exact within-corpus rank and therefore a
function of `raw_score`. Storing it costs 24.7 GB. A **466 KB knot table** beside the data carries
the reconstruction curve instead, and carries an **interval** per printed score rather than a point,
because the artifact prints `raw_score` to four significant digits and `PHRED` to six. That interval
is the useful part: **a threshold is unsafe iff it lands inside a knot's span**, which is checkable
in advance from 466 KB without reading a data row. Genome-wide, exactly **one** knot straddles any
integer threshold between 1 and 50 — `0.00076`, 676,356 rows, spanning 2.99961 to 3.00027. Every
other threshold is decided.

**`raw_score` is `Int32` at a scale of 10⁵, and the losslessness is checked rather than asserted.**
Both published columns print at most five decimals, so an integer scale is exact where `Float32` is
both larger *and* lossy. The builder refuses a value that does not land on the grid instead of
rounding it, so if upstream ever widens the column the build stops rather than silently disagreeing
with its own source.

**One consumer-facing caveat, measured:** the exactness is about the **decimal**. Recovering a float
with `raw_score_e5 / 1e5` disagrees with `float(printed)` on **53% of rows** — the division rounds a
second time and lands one ulp away. Compare in the integer domain (`score >= 0.1` is
`raw_score_e5 >= 10_000`) and it never arises.

**The artifact is 34.2 GB**, which is the figure the design quoted — see the entry above for why
this said 43.0 GB for several hours and what the difference was.

**Absence stays row-absence.** AVI covers about 95% of the assembly and writes 672,931 genuine
zeros, so an unscored position has no row while a scored-zero position has a row holding zero.

The snapshot carries the Output Terms' **"Use restrictions" section as a `LICENSE.txt` beside the
data**, because restriction 3b requires it to travel *inside* a derivative rather than as a link
when the distributor attaches terms of their own — which a module's `sources.csv` is. `release.json`
records the artifact's own timestamp, which is legally load-bearing rather than provenance hygiene:
the Output Terms pin the applicable version to the date the Output was generated.

**`commercial_use` is recorded as unknown, not permitted** — RM195. The Additional Terms define a
Permissive Use class and grant it commercial use, then delegate *membership* to a sign-in-gated page
that nothing in `docs/vendor/` pins. `None` is never `False`, and unknown commercial terms warn
rather than gate.

## 2026-09-10 — RM192: the AlphaGenome Atlas client, on two packages

`just-dna-enricher` gains a working client for the AlphaGenome Atlas — Google DeepMind's
precomputed variant scores, served over gRPC — and it costs **two packages**, not the SDK's
forty-seven.

**The measurement that decided it.** `uv add alphagenome` resolves to **550 MB and 47 packages**
(re-measured into a clean venv on 2026-09-11; this entry first said 255 MB and 81 — the count was
never run at all, and the size does not reproduce)
(anndata, pandas, scipy, zarr, h5py, numcodecs, pyarrow, matplotlib, seaborn, pyfaidx, absl-py,
fsspec) against a tier whose entire runtime list is httpx/tenacity/huggingface-hub/typer/ga4gh.vrs.
Six of the twenty dependencies that wheel declares are never imported on any scoring path, and
`atlas.py` imports `anndata` at module level so even the SDK's own import path costs 242 MB. The
Atlas score fields are plain `bytes` and the request filter is an AIP-160 string, so `grpcio` +
`protobuf` reach every RPC and `struct.unpack` from the standard library decodes the scores —
**19 MB and +2 packages**, measured in a clean venv on 2026-09-10 at grpcio 1.83.1 / protobuf
7.36.1.

**What a consumer does.** `pip install just-dna-enricher[atlas]`, from a checkout, then
`just-dna-enricher atlas generate` once. The bindings are generated from the three Apache-2.0
`.proto` sources vendored in `docs/vendor/alphagenome_protos/` rather than committed, so what the
repository carries is reproducible input rather than machine-written output. **The extra is
checkout-only for now** — an installed wheel has neither the sources nor the bindings, which is
filed as **RM196** rather than papered over: the client's import is guarded and names the command
to run.

**The error contract is the part worth reading.** The service says no in three ways with three
different remedies, and the types keep them apart: `AtlasUnavailable` (retry), `AtlasRefMismatch`
(your `REF` disagrees with GRCh38 — and the server names the real base, which
`@va-omits-ref` says only this tier can discover), and `AtlasNotScored` (an indel, or a quantile
that saturated off the top of the `float32` scale). `AtlasNotScored` deliberately does **not**
derive from `AtlasRefused`, so an `except AtlasRefused` cannot swallow it and record a zero for a
variant the service never claimed to have scored.

**What is deliberately absent**, filed rather than improvised: no `tenacity` layer over upstream's
vendored retry policy, no shared pacing gate, and no interval RPC — that one is RM194's.

The `alphagenome` extra is **deleted**, and the comment block in `enricher/pyproject.toml` that
argued the light client "is not declarable here" went with it: commit `1f9a84a` had already refuted
it by vendoring the sources, and an argument against what the file now declares is worse than no
comment at all. Twenty-five tests moved into `testpaths` with the code and all twenty-five are
green, including the four live ones against the real service.

## 2026-09-10 — PROPOSAL 0.7 PT4: adopting AlphaGenome as RM191–RM195

**The first live proposal since PT3 closed on 2026-09-03**, and the point at which eleven rounds of
measurement in [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md) become a build.
[PROPOSAL_0_7_PT4](proposals/PROPOSAL_0_7_PT4.md) wins over the roadmap files until its items land.
**Additive throughout — a cache lane, an optional extra, enricher checks and a drafting provider add
no authored column at all**, so the round fits the uncut 0.7.0.

- **RM191 — the AVI artifact as a derived cache lane.** 88.5 GB of tabix TSV to **34.4 GB** of parquet,
  `raw_score` as `Int32`×10⁵ (exactly lossless; `Float32` is larger *and* lossy), and **`PHRED` not
  stored at all** — the 466 KB knot table reconstructs it with zero threshold misclassifications.
  Operator-built, never fetched: the source is 88.5 GB behind a sign-in.
- **RM192 — the Atlas client on two packages, and the `alphagenome` extra deleted.** 22 MB in a new
  `[atlas]` extra against 550 MB and 47 packages for the wheel, six of whose declared dependencies are
  never imported on any scoring path. Already built and tested as `probes/alphagenome_poc/`.
- **RM193 — the Atlas as a resolver, not a source.** Knot-straddle refinement (the API's `raw_score`
  carries ~7 significant digits against the file's 4), `REF` validation that **names the real base**,
  and `UNIMPLEMENTED` recorded as the third state. Reports, never repairs, and refuses an unbounded
  refinement.
- **RM194 — gene-scoped subslices, and the ±512 kb horizon.** Measured: gene-filtered scores reach
  +500 kb and vanish at +700 kb. The filter is required rather than optional — unfiltered fails
  `RESOURCE_EXHAUSTED` — and at ~50 minutes per gene this is a panel tool, never genome-wide.
- **RM195 — `commercial_use=None`, not `True`.** The Terms define the Permissive class but delegate
  membership to a page nothing in `docs/vendor/` pins, so the claim that AVI is commercially usable
  rests on a reading the repository cannot verify. Unknown is a value; it resolves by saving one page.

**The round's standing rule is measured-not-inferred**, and it is not rhetoric: four of the probe
document's own claims were refuted by later measurement, every one a plausible reading of upstream
prose that the bytes then contradicted.

## 2026-09-10 — a 502 KB knot table replaces both the `PHRED` column and the API refinement

Eleventh round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md) § 4.7.2. No `RMn`, no adoption.

- **Rebuilding `PHRED` through the API is 272 days.** 8.81 billion variants at the measured **375
  variants/s** (the interval RPC, 10 workers) is 23.5 M seconds in ~**92 million RPCs**; single-variant
  calls would be 45 years, and even the 14.2% of rows on an ambiguous knot is 39 days. It is also the
  wrong shape of request: prohibition 3 bars republishing the Services, the licence is revocable, and
  credentials are personal — 92 M calls on a personal key to reconstruct a file that is a download.
- **The `raw_score` value set saturates, so the ambiguity is enumerable.** Four-significant-digit
  printing makes it a fixed grid: chr22 alone shows 40,204 distinct values, and adding ~400 M more rows
  across five other regions grows it to **40,888 — 1.7%** — while the **2,001 ambiguous knots and the
  0.000700 widest span do not move at all**.
- **So ship the knots, not the column.** `(raw_score, phred_lo, phred_hi, n)` over ~41,000 rows is
  **501,592 bytes** as parquet (381,432 without counts), and it carries three things at once: the exact
  reconstruction curve, the per-knot ambiguity **interval** — so an ambiguous row reports
  `[lo, hi]` rather than a point, which is `@tri-state-is-the-house-algebra` rather than a workaround —
  and threshold safety decidable by scanning 41,000 rows instead of 8.8 billion.
- API refinement then shrinks to a last resort: only rows on a knot straddling the threshold actually
  in use — ~633,000 genome-wide at threshold 3, **zero at every other integer threshold from 1 to 50**
  — and only if a caller insists on a point estimate where the data supports an interval.

## 2026-09-10 — the precision the file lost is on the API, and neither surface is a superset

Tenth round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md) § 4.7.1. No `RMn`, no adoption.

- **The 3.56e-4 residual is a publishing artefact of the TSV, not a model limit.** The Atlas returns
  `raw_score` as a `float32` — about **seven significant digits against the file's four**. Tested at
  the exact atom that causes every threshold-3 flip: six rows the file prints identically as `0.00076`
  come back as `0.000758832 … 0.000764675`, in an order that makes the file's own `PHRED` **perfectly
  monotone**, and the `PHRED` derived from them reproduces the published column **exactly at all five
  decimals**. The tie was never a tie in the model.
- **Neither surface is a superset of the other**, which is `@two-surfaces-two-denominators` as sharp as
  it gets. The API wins on `raw_score` everywhere; the **file** wins on `PHRED` above 72.247, where the
  API's `float32` quantile saturates at exactly 1.0 and the file still carries values to 89.451. There
  is no single surface carrying the artifact at full fidelity.
- **No other download helps.** The splicing artifact publishes at the same four significant digits, and
  the SHAP artifact carries the eighteen model *features* — also four — and **no AVI score column at
  all**. `AVI_SCORE_FEATURE_IMPORTANCE`, which does sum to the score, exists only as an Atlas scorer.
- So the shape this suggests is not a choice between surfaces but **a bulk build plus targeted API
  refinement**, with §4.8.1's knot rule saying exactly which rows need it — a threshold inside a knot's
  span — and 161 ms per variant making a few thousand of them a matter of minutes.

## 2026-09-10 — sixteen bits for `PHRED` is dominated by not storing it at all

Ninth round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md) § 4.9.1, one question:
`PHRED` rescaled into `UInt16` rather than `Int32`×10⁵. No `RMn`, no adoption.

- **It loses to the free option on both axes.** A rescaled `UInt16` costs **16.3 GB** genome-wide to
  deliver `max |err| 7.63e-4` and 6,615 threshold flips, while **dropping the column entirely** and
  rebuilding it from `raw_score` costs **nothing** and delivers `3.56e-4` and 1,218 flips. Twice as
  inaccurate and five times as flip-prone, for 16 GB. There is no operating point where it wins.
- **And it is not a tuning problem.** Beating the reconstruction's 3.56e-4 needs a uniform scale of at
  least **1,404**, putting the top of the 89.45 range at **125,632** — nearly twice what `UInt16`
  holds. 65,536 codes over that range is a mean spacing of 1.37e-3 however they are assigned, so **no
  uniform 16-bit encoding can match a column that is free.** A density-weighted non-uniform code could
  in principle do better in the dense low-`PHRED` region; it was not measured, and it would still have
  to beat free.
- So the roster is two entries, not three: **`Int32`×10⁵ when the rank must be exact, nothing when it
  need not be.** `Float32` remains worse than both — larger than `UInt16` and lossy where `Int32` is
  not.

## 2026-09-10 — the reconstruction residual reranks, but only inside ties the rounding made

Eighth round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md), following the previous
round's `3.56e-4` residual to its consequences. No `RMn`, no adoption.

- **Threshold flips are lumpy, not smooth, and the lumps are diagnosable** (§4.8.1). Across a 36 M-row
  slice, every integer threshold from 1 to 50 flips **zero rows** except **3**, which flips **1,218 at
  once** — and all of them come from a single printed `raw_score`. `0.00076` occurs 8,443 times on
  `chr22` and spans `PHRED` 2.99961–3.00027, straddling 3.0, so the curve's mean lands a hair below
  and the whole atom moves together. That turns an error bar into a **decidable rule**: a threshold is
  unsafe iff it falls inside a knot's span, 2,001 of 40,204 knots span more than one `PHRED`, the
  widest span is 0.000700, and exactly one integer threshold in 1–50 is unsafe. A "sharp 50" is safe.
- **Rounding does not mend it and makes the worst case worse** (§4.8.2). Rounding to 10⁻³ makes 97.4%
  of rows compare equal, but the **maximum residual rises from 3.6e-4 to 1.0e-3**, because two values
  3.6e-4 apart can land on opposite sides of a grid line. It hides the common case and worsens the
  rare one, and it cannot recover what the fourth significant digit already lost.
- **Reranking is pervasive but microscopic** (§4.8.3): **15.74%** of rows change rank, mean shift 143
  places, but the **largest move anywhere is 3,168 of 36 M — 0.0088 of a percentile**. So "the
  ordering is preserved" is false and "the ordering is usable" is true; the churn is entirely inside
  ties that `raw_score`'s rounding created.
- **Integer packing is strictly better than `Float32`** (§4.9). Both columns print **at most 5
  decimals** (measured over all 117 M `chr22` rows), so `Int32`×10⁵ is **exactly lossless** while
  `Float32` is larger *and* lossy. Whole rows: **59.2 GB against 67.9 GB**, and 34.4 GB keeping
  `raw_score` alone. `Float64` beats `Float32` on `raw_score` for the same reason — a 5-decimal value
  has long runs of zero mantissa bits in `f64` that `f32` rounding scatters into noise. The lesson
  generalises past this source: **where a source publishes fixed decimals, a float is the wrong
  container.**

## 2026-09-10 — where AVI's bytes go, whether `PHRED` is droppable, and what a negative means

Seventh round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md), three measurements
answering three questions the size table raised. No `RMn`, no adoption.

- **The 88.5 GB → 69 GB gap is not container overhead** (§4.5). bgzip's block headers are 0.03% and
  the `.tbi` is 3.2 MB. Uncompressed the TSV is **310 GB**, so DEFLATE already gets 3.5× on it. What
  parquet cannot beat is the payload: written in isolation the two float columns are **54.7 of 67.9
  GB — 80%** — while `pos` is 11.0 GB and `ref`/`alt`/`chrom` together 2.1 GB. Text holds up because
  the values only ever had 4–6 significant digits and DEFLATE squeezes the rest, where an IEEE float
  stores a full mantissa of noise the source never had. Quantising `raw_score` to `Int32`×10⁵ — its
  real precision — costs **2.41 B/row against `Float32`'s 3.15**, and `Float64` beat `Float32` for the
  same reason. An earlier draft of §4.4.3 labelled its float column `f32` when it was `f64`; corrected.
- **`PHRED` is monotone in `raw_score` but not recomputable from it exactly** (§4.6). Zero negative
  steps across `chr22`'s 40,204 distinct values, so there is one 1-D empirical curve. Applied to three
  disjoint regions totalling 59.9 M rows, reconstruction gives mean `|Δ| 2.2e-5`, **max 3.56e-4**, and
  `Σ|Δ|` of 322–765 against an `ε·N` budget of ~3e-9 — the machine-epsilon test fails by eleven orders
  of magnitude. The cause is not float error: the file prints `raw_score` to **four** significant
  digits and `PHRED` to **six**, so 2,001 raw values carry up to **68** distinct `PHRED`s each. It
  reclassifies **zero rows** at `≥10` or `≥20`, so it is exact for triage and lossy for reporting a
  rank — and the framing inverts: `raw_score` is published too coarsely to regenerate `PHRED`.
- **A negative `AVI` is low conservation, not down-regulation** (§4.7). `AVI_SCORE_MODEL_FEATURES` and
  `AVI_SCORE_FEATURE_IMPORTANCE` are Atlas scorers returning 18 values each, and they are the SHAP
  file's columns in order — verified by matching feature 0 against the splicing artifact at two loci
  (4.0252 vs 4.025, 0.0345 vs 0.03451) and against its absence at a third. At both negative variants
  probed the whole score is one feature, the signed `CACTUS_241_WAY` at −20.0 and −11.5, with
  attributions of −1.23 and −0.70 and everything else near zero. The nine regulatory features are all
  `MAX_ABS_*` — sign discarded before the model sees them — so **no expression direction exists
  anywhere in the feature set**. The axis is benign ↔ damaging. The positive extreme decomposes as a
  stop-gain (attribution 1.63), a splicing effect (1.29) and AlphaMissense 0.92 (0.83). Also worth
  noting: `ALPHAMISSENSE` comes back `nan` on non-coding variants, so one input distinguishes
  unmeasured from zero where `MERGED_SPLICING` does not.

## 2026-09-10 — AVI measured whole, and its `PHRED` turns out to be a size dial

Sixth round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md): the 88.5 GB AVI
artifact extracted and passed over in 46 minutes, 24 contigs, 12-way. No `RMn`, no adoption.

- **AVI is genome-wide where splicing was not**: **8,812,917,339 rows** over 2,937,639,113 positions,
  ~95% of the primary assembly against splicing's 42%, and 2.25× the rows. `raw_score` is **signed and
  49.30% negative**, so an ingest calling `abs()` discards what half the corpus says, and it writes
  **672,931 exact zeros** where the splicing artifact had none — so `0.0` cannot be an absent sentinel
  here either.
- **`PHRED ≥ p` keeps exactly `10^(-p/10)` of the corpus** — 79.4321% at ≥1, 10.0002% at ≥10, 0.9999%
  at ≥20, 0.0100% at ≥40, matching the transform to four significant figures across four orders of
  magnitude. The column is the variant's exact percentile rank among all possible SNVs, so **its
  histogram is a straight line by construction**: no shoulder, no natural cut, nothing to discover.
  What it *is* is an unusually honest dial — state the budget, read off the threshold.
- **That refutes an inference this document had already drawn.** From the upstream FAQ alone it looked
  as though the rarity axis was already inside the calibrated score, the background being ~300 K common
  variants at MAF > 0.01. An all-possible-SNV corpus scored against a common-variant background would
  be visibly shifted; it is not shifted at all. The FAQ describes the API's `quantile_score` for the
  recommended scorers, and AVI's published column behaves differently. **`PHRED` is not a rarity
  comparison and cannot stand in for §5's missing allele-frequency axis.**
- **Thresholding on `PHRED` drops every negative-scored variant.** Every row above `PHRED` 5 is
  positive; at ≥1, 36.17% are still negative. A rank discards sign, and nothing in the column names
  warns of it — a design decision disguised as a filter. *Negative-scored*, not *down-regulating*:
  `AVI_SCORE` is not among the seven scorers the Atlas marks `is_signed` and its quantile is [0, 1),
  so the source states no direction and reading one in would be `@field-description-is-a-claim`.
- **Sizes at each cut**, measured on `chr22` and scaled: 69.0 GB for everything with both columns as
  `f32`, **34.4 GB keeping `raw_score` alone**, 6.7 GB at ≥10, 662 MB at ≥20, 70 MB at ≥30. **AVI
  still fits whole, but only one way**: a both-column build needs a cut between ≥1 and ≥5 to reach
  40 GB, while `raw_score` alone holds every row inside the budget with the sign intact — and drops
  nothing unrecoverable, since `PHRED` is the rank and recomputes from a complete `raw_score` column.
  The information lives in `raw_score`, whose magnitude histogram is a genuine lognormal-ish hump
  peaking at 0.032–0.056 with 20.5% of rows.
- **The API saturates where the download does not.** `calibrated_scores` is a `float32`, so the
  largest quantile it can carry caps a derived Phred at **72.247** — and the artifact reaches
  **89.451**. At `chr22:30339156 C>A` (file: `PHRED 84.10132`) the API returns `calibrated = 1.0`
  exactly and the rank is gone, while `raw_score` still agrees to five decimals. About **1,300 rows
  genome-wide**, and they are the highest-impact ones, so `@two-surfaces-two-denominators` applies to
  AVI after all — narrowly, on the rank and not the magnitude. The PoC client had clamped at the FAQ's
  Phred 50 and would have rewritten those as fifty; the clamp is gone and saturation now raises.

## 2026-09-10 — the light Atlas client is declarable after all, and now it is built

Fifth round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md), after reading the upstream
repository rather than the rendered docs. Still no `RMn`, still nothing imported by a shipped package.

- **§6.2 said the 22 MB client was "not declarable". That was wrong.**
  `github.com/google-deepmind/alphagenome` is Apache-2.0 and ships the four `.proto` sources its own
  wheel generates bindings from (`hatch_build.py` calling `grpc_tools.protoc`). The Atlas surface needs
  three of them — **28 KB** — so vendoring those and declaring `grpcio` + `protobuf` is a real
  dependency set. Corrected in place, and the option list went from three shapes to four.
- **[`docs/probes/alphagenome_poc/`](probes/alphagenome_poc/README.md) is the blueprint, test-proven.**
  A working client with **23 passing tests**, 20 needing no network. An AST walk asserts its
  third-party imports are exactly `{grpc, docs}`, which makes the 22 MB figure a property of the code
  rather than a claim in prose; the bindings regenerate from the committed sources; and a live test
  asserts the RPC returns what the 88.5 GB AVI artifact contains. Scores decode with `struct.unpack` —
  numpy is not needed either. It is **outside `testpaths`** on purpose, so the 4,332-test suite is
  unchanged.
- **One real mistake, caught by writing it.** protoc bakes the staged path into every cross-import, so
  staging at upstream's own `alphagenome/protos/` produces a package literally named `alphagenome`
  that shadows the real wheel for anyone with both installed. Staging under the full package path
  fixes it and removes the `sys.path` insertion at the same time;
  `test_the_generated_bindings_do_not_shadow_the_upstream_package` pins it.
- **The error contract is where the house rules land.** Three refusals with three different remedies —
  `AtlasUnavailable` (retry), `AtlasRefMismatch` (the caller's `REF` disagrees with GRCh38, and the
  server names the real base), `AtlasNotScored` (an indel: the answer does not exist). The third
  deliberately does **not** derive from the second, so `except AtlasRefused` cannot swallow it and
  record a zero for a variant nobody scored.
- **The upstream FAQ defines `calibrated_scores`**: the quantile score, an empirical rank against a
  background of **common variants, MAF > 0.01 in any gnomAD v3 population**, ~300 K of them, capped at
  ±0.999990 — so `PHRED` cannot exceed **50**. That matters for §5: **the rarity axis is already inside
  the calibrated score**, and pairing `PHRED` with gnomAD MAF double-counts the same reference set.
- **The merged-splicing discrepancy is not an abs-versus-signed slip.** Upstream's own
  `compute_merged_splicing_score` takes a signed `max`; re-running with it changed nothing, so §6.3's
  finding stands with one candidate cause ruled out rather than assumed away. And the only mention of
  "motif" in the whole repository is the quick-start's note that contribution scores are what discover
  them, naming **tfmodisco-lite**, **tangermeme** and **tomtom** — outside tools. §6.5 confirmed.

## 2026-09-10 — what the API adds over the files is resolution, and motifs are not a dataset

Fourth round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md), measuring the network
surface against the offline copies now that all three artifacts are on disk. No `RMn`, no adoption.

- **Three surfaces, not two** (§6.4). The bulk files, the **Atlas** service (precomputed) and the
  **model** service (computed on demand) differ in a way that matters: indels work on the model API
  and are `UNIMPLEMENTED` on Atlas, exactly as they are absent from the files. Atlas also **validates
  `REF` against the assembly** and names the real base in the error, where a file lookup just misses —
  `@va-omits-ref` answered by the source rather than by us.
- **The API's addition is resolution, not more scores.** One variant unfiltered returns **36,152
  values across 22 scorer blocks** against the files' 20 columns. The breakdown is the finding:
  `CHIP_TF` comes back as **1,617 named tracks** where the SHAP file carries one `MAX_ABS_CHIP_TF`,
  `CHIP_HISTONE` 1,116 against one, `RNA_SEQ` 37 genes × 371 tracks against one. `MAX_ABS_` is a lossy
  aggregate and the **name** is what the file throws away. Median single-variant latency 161 ms, so it
  is not a bulk surface and does not pretend to be.
- **Motifs are not a dataset at either surface, and the announced "Motif datasets" block nothing**
  (§6.5). The string "motif" appears nowhere in the SDK and none of the 22 scorers is one. What reads
  a motif is in-silico mutagenesis, and `query_interval` over a 200 bp window returns a
  **600 × 1,617** ISM matrix in **1.6 s** with a `transcription_factor` column naming every track. The
  files hold a genome-wide ISM matrix already — that is what a score for every SNV *is* — but with the
  TF identity and cell type aggregated away. So the motif conclusion holds and its reason does not:
  the API is the only route because a motif needs per-track resolution, not because a motif dataset
  sits behind it. Motif work is per-locus and network-bound, which puts it on the enricher side as a
  check about a variant, never as something a compiled module carries.

## 2026-09-10 — the Output Terms want the licence inside the artifact, and the dep moved to an extra

Third round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md). Still no `RMn` and still no
adoption; what changed is that the terms are now readable from the repo and the dependency question has
a landed answer.

- **`alphagenome` is an optional extra, not a core dependency of the enricher.** A default install is
  back to its 45-package closure; `just-dna-enricher[alphagenome]` adds 36 more (anndata, pandas,
  scipy, zarr, h5py, matplotlib, seaborn, pyarrow, …). The 22 MB protos-only client measured in §6.2 is
  **not declarable** — the generated stubs ship only inside the wheel, so the light path is
  `pip install --no-deps alphagenome grpcio protobuf`, a deployment recipe rather than a dependency
  specifier, and declaring it would mean vendoring the protos. Nothing imports either yet.
- **Four terms documents are now pinned in `docs/vendor/`** with `pdftotext` extractions and recorded
  hashes: the Additional Terms (2026-09-08), the **Output Terms of Use** (Effective 2025-06-25), the
  Google Terms of Service (2026-07-30) and the Google APIs Terms of Service (2021-11-09). Two binding
  documents are still missing, and §2.8 names them — the Generative AI Prohibited Use Policy, and the
  website section that says **which artifacts are Permissive**, which is the only statement of the
  single most consequential claim in the whole probe.
- **The Output Terms add three things the Additional Terms did not say** (§2.7). The licence text must
  travel **inside** a derivative rather than as a link — restriction 3b makes the "Use restrictions"
  section an enforceable provision anyone attaching their own terms must carry, which is the shape
  `SNAPSHOT_LICENSE_FILENAME` already has for ClinPGx. Google may demand deletion **on breach**, not
  only on termination. And the applicable version is pinned to **the date the Output was generated**,
  which turns an artifact's timestamp into a legally load-bearing field and is the argument for
  recording `license_sha256` and a dated `dataset` rather than linking a live page. The document also
  predates the Atlas by fifteen months and carries no AVI carve-out at all.
- **The SHAP artifact is a 20-column feature table, not an opacity** (§1.5): `MERGED_SPLICING`, nine
  `MAX_ABS_*` modality scores, and three third-party features — `ALPHAMISSENSE`, `CACTUS_241_WAY`,
  `PHASTCONS_470_WAY` — so a module carrying those columns stacks terms rather than inheriting one
  set. Its `MERGED_SPLICING` is the splicing artifact **rescaled by 3.345 ± 0.043**, not copied, so
  neither file recovers the other exactly and a module must say which it read. And it writes `0.0`
  where the splicing pipeline never scored a position — 2.42 M of 2.95 M rows in the window measured —
  so the source itself collapses unmeasured into no-effect, `@unreachable-not-absent` occurring
  upstream of us. Its `IS_INSERTION`/`IS_DELETION` columns are constant `0` across 8 M sampled rows
  despite the filename, so the SNV-only finding survives being checked.

## 2026-09-10 — the AVI artifact is a different corpus, and a 22 MB client reaches all of it

Second round on [probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md). Still no `RMn`, still no
adoption, and **`alphagenome>=0.9.0` is deliberately left uncommitted** in `enricher/pyproject.toml` —
adding it is the decision §6.2 exists to inform.

- **The sizing in §4 was the splicing artifact and nothing else**, which §4.3 now says in its first
  line rather than its last paragraph. AVI is not a bigger version of it: `raw_score` is **signed**,
  its rows start at `chr1:10001` rather than 65,409 (so plausibly genome-wide, ~2.4× the rows), and
  its `PHRED` is not a second score — `PHRED = −10·log₁₀(1 − calibrated)` reproduces the file exactly
  from the API's calibrated percentile, so a parquet needs two columns and not three.
- **A complete Atlas client costs two packages.** The Atlas service (`gdmscience.googleapis.com`,
  `x-goog-api-key`) serves the precomputed scores — **22 scorers**, the 283.9 GB SHAP breakdown among
  them — and the generated protos with `grpcio`/`protobuf` reach all of it: the score fields are plain
  `bytes` that `frombuffer('<f4')` decodes and the request filter is an AIP-160 string. Measured as
  real venvs: **22 MB** protos-only, 85 MB with numpy, **242 MB** for the SDK's own import path
  (`atlas.py` imports `anndata` at module level, which drags scipy/zarr/h5py), 255 MB for
  `uv add alphagenome` — that last figure does not reproduce, and re-measuring it on 2026-09-11 gave
  **550 MB across 47 packages** (probe § 6.5.1). Six declared dependencies — matplotlib, seaborn, pyfaidx, absl-py, fsspec,
  pyarrow — are never imported on any scoring path. Against a tier whose whole list is
  httpx/tenacity/huggingface-hub this is the "dependency tiers are sacred" question, not a size one;
  §6.2 states three shapes (core deps, optional extra, or no client at all) and picks none.
- **The two surfaces agree for AVI and not for splicing** — `@two-surfaces-two-denominators`, measured
  rather than assumed. The AVI file is the API's float32 printed to five decimals. The splicing file is
  not reachable from its own documented merge formula (2.81 against a stated 2.735, 1.83 against
  2.112), and at `chr1:65409` — 10 bp upstream of *OR4F5* — all three splice scorers return zero rows
  at both 128 KB and 1 MB windows while the file scores it 0.003052.
- **The source names its own threshold**, which replaces the invented ones: the splicing docs call
  >1.0 a substantial effect, and that is 9,761,281 rows, 0.249% of the corpus, ~62 MB as parquet.

## 2026-09-09 — AlphaGenome Atlas read as an exploration: three artifacts, three licence answers

**No code, no `RMn`, no adoption.** Google DeepMind published the AlphaGenome Atlas on 2026-09-08 —
precomputed molecular predictions over every possible human SNV — and this is the exploratory read of
what it would take to carry any of it. The record is
[probes/ALPHAGENOME_ATLAS.md](probes/ALPHAGENOME_ATLAS.md); the terms it quotes are pinned in
`docs/vendor/` as the maintainer's saved PDF plus a `pdftotext` extraction, so §2's clauses are
greppable and hashed rather than re-fetched from a sign-in-gated single-page app.

- **The three bulk artifacts are not one licence, and the one already downloaded is the restricted
  one.** Only *AVI SNV scores* (88.5 GB) is a "Permissive Use Downloadable Artifact", usable
  commercially and by commercial organizations; the merged splicing scores (20.6 GB) and the AVI
  feature-importance/SHAP scores (283.9 GB) are non-commercial-only. The Terms make the split a
  definition: the AVI Score is carved out of nearly every prohibition and the *AVI Score Feature
  Breakdown* is expressly not part of it.
- **Four things the Terms need that `SourceRow` cannot say** (§2.6), the first of which is not a use
  restriction at all: eligibility is a bar on **who may hold the data** — "aren't available for any
  commercial entity, even if conducting non-commercial work" — where every gated source the repo
  already carries restricts only what may be *done*. The other three are the no-training-a-similar-model
  clause, a **revocable** licence with a delete-and-tell-third-parties termination obligation against
  P4's frozen digests, and a notice requirement that must travel with a derivative *and* state the
  modifications made to it. Two further shapes are existing gotchas rather than gaps:
  `@acquisition-gate-is-not-a-read-gate` (eligibility gates the download; commercial use of the
  downloaded AVI artifact is expressly permitted) and `@write-the-sourcerow`'s `(source, layer)` key,
  which one source with two licence classes would collide on.
- **The corpus was measured, not sampled** — 3,924,674,451 rows over 1,308,224,817 positions, exactly
  three ALTs each, `chr1`–`chr22`/`X`/`Y` and no `chrM`, covering ~42% of the assembly rather than all
  of it. The score has **no tail toward zero**: 86.7% of rows sit between 0.032 and 0.100 and 0.32%
  fall below 0.01, so discarding "the negligible 90%" is a threshold against a background lump, not a
  filter of zeros. A first pass over the leading 20 M rows of `chr1` would have sized a slice ~55% too
  large; the whole-file numbers are in §3.
- **Size turned out not to be the constraint.** Measured on `chr22` and scaled: the entire corpus as
  parquet (`UInt32` at 10⁻⁶, one row per position, three ALT columns — **verbatim**, since the source
  states six decimals) is **~11.4 GB with nothing discarded and no digit lost**, and a ≥0.1 slice is
  ~1.1 GB. So the design question is not
  which slice fits a budget but whether the artifact is a *lookup table* (absent means unscored) or a
  *finding list* (absent means unscored **or** below threshold, a fresh instance of
  `@unreachable-not-absent`). §4.2 states both and picks neither.
- **The rarity axis exists offline and is 6% populated**, which is worse than absent. The Ensembl
  snapshot the enricher already provisions carries `MAF`/`MAC`, so no new download is needed — but on
  `chr22` only 6.1% of its SNVs have a value, and after the join only **0.61% of AlphaGenome's ≥0.1
  slice has a frequency at all**. "Score ≥0.1 and rare" is ~1.6 M rows genome-wide, small because the
  column is 94% null rather than because the biology says so: `MAF` absent means unmeasured, never
  rare, and a build that filters on it answers a different question than the one asked. §5 states the
  four honest options. Separately, only 9.95% of AlphaGenome's SNVs are observed variants at all, so
  intersecting changes the corpus kind. And **the bulk artifacts are SNV-only**, so rare indels are
  not a slice of them — they exist only through the API, which is per-request, returns 367-track
  matrices rather than scalars, and carries no AVI carve-out.
- `ALPHAGENOME_API_KEY` joins `.env.template` with the PharmVar-shaped warning: personal under
  prohibition 7a, never in a module, fixture or snapshot.

## 2026-09-09 — the pre-cut audit: what a green suite and a passing sweep did not see

**Found by a code audit against the house rules rather than by a failure**, run after the 2026-09-01
readiness measurement had gone 138 commits stale. Every gate was re-measured first and held (the
table in INTEGRATION_0_7 § 5 carries the commit); the items below are what reading the code found
behind the green. Each landed as its own commit with the test that pins it.

- **`resolution.csv`'s writer kept its column list by hand, twice** (`just-dna-enricher`, no output
  change today). `enrich._FIELDNAMES` was a literal in sync with `ResolutionRow` by coincidence,
  paired with a per-column dict literal in `_write_resolution_csv` — the shape `SOURCES_FIELDNAMES`
  had when it lost `redistribution`, and quieter here because `DictWriter` raises nothing for a model
  field the dict simply omits. The next optional column on `ResolutionRow` would have been dropped by
  every enrich run, and a fact column among them would have made `resolution_signature` disagree
  between a hand-filled and an enricher-filled table. Now `list(ResolutionRow.model_fields)` and a
  generic renderer, the idiom every sibling writer already uses; reproduced on the old writer by
  subclassing the model with one extra field, and pinned by the equality plus a full-row read-back.

- **An overlay spelling one key two ways defeated its own coherence rule** (`just-dna-format`; a
  check gains reach, no schema change — INTEGRATION_0_7 § 1 lists it as the fourth check that can
  newly refuse). `_canonical_key_cell` had repaired the *match* — `member=AFR` reaches the `afr` row —
  but `apply_overrides` and `update_targets` still *grouped* by the raw spelling, so two spellings
  were two key groups with one operation each and "one operation per key group" had nothing to
  refuse. Reproduced: an `update` under `AFR` beside a `suppress` under `afr` corrected the row and
  then deleted it with no error, and two `update`s of `faf95` under the two spellings kept the later
  value with the author's first correction silently absent. Grouping now runs through the model
  (`_key_groups`), and a merged group with more than one spelling is refused on a mixed operation or
  a twice-stated field, naming both spellings and the stored key. Two spellings carrying one
  operation on different fields stay one coherent group. The pre-flight `overlay_coherence_errors`
  is unchanged (it has no table to canonicalize against), which is why the refusal lives in the
  function both `validate` and `compile` call.

- **Three clients leaked on a 200 that is not JSON** (`just-dna-enricher`; no schema change). The
  contract test drove a 5xx, a transport failure and a 404, and a maintenance page served with a 200
  is none of those: `raise_for_status()` passes it and `.json()` raises a bare `JSONDecodeError`.
  `identifiers` (OLS4/HGNC) let it reach `cli.py`'s `except ValueError` arm, which sits before
  `except IdentifierUnavailable`, so the run was filed as "rows will not load" and skipped the
  `unreachable` attestation; `ensembl`'s GraphQL leg answering HTML never fell through to REST and
  aborted `enrich` mid-loop; `grch37.variants_at` raised out of a three-valued method. All three now
  translate (`IdentifierUnavailable`, `EnsemblError` → the `(None, None)` withhold, `None`). The
  contract test gains the leg over every client, a `WITHHOLDING_CLIENTS` table pins the withheld
  value across all three legs for the two clients whose contract is a value rather than an
  exception, and the discovery guard now keys on owning an `httpx.Client` rather than on a `Client`
  suffix — `EnsemblResolver` had been invisible to it since RM101. Fourth appearance of
  `@client-exception-contract` in AGENT_NOTES.

- **A directory is not a snapshot — three cache-side repairs** (`just-dna-enricher`; no schema
  change). *(1)* The derived-lane parent guard judged a parent by `is_dir()`, and every adapter
  `mkdir`s before it downloads, so a ClinVar fetch cut mid-body left an empty `out/clinvar/` that the
  guard accepted; `mitomap_miss` then ran, its join found no parquet, and the **child** was the lane
  reported FAILED — the arm the guard's own docstring forbids. Parents are judged by their lane's
  resolver now (`_snapshot_at`), and a supplied path with no payload is reported missing by name
  rather than silently swapped for the machine's older cache. *(2)* `prepare_lane` read `resolve()
  is None` as "absent" and renamed its staging directory onto a target that could exist with no
  payload, so `Directory not empty` escaped the whole `cache prepare` with every later lane
  unattempted; it refuses before the build now, naming `cache prune`, since provisioning never
  deletes, and `prepare_caches` isolates each lane the way `cache pull` always has. *(3)*
  `net.stream_to_file` removed its `.part` only on `httpx.HTTPError`, so a disk that filled mid-body
  left the partial its docstring promised was gone; removed on every failure now, translated only
  for the transport.

- **A rejected partial row widened the author's header, and both drafting writers truncated the
  author's file in place** (`just-dna-compiler`, drafting surface only; no artifact change).
  `append_partial_rows` computed what the batch fills over every partial *before* the loop rejected
  any, so a column only an invalid row filled — or only an already-present row, or a raw `""` —
  was added to a hand-authored CSV, empty in every row; `append_rows` had always decided it over the
  rows it writes. Now decided over the accepted rows, with a blank counting as unfilled, and a dry
  run reports the extension it would have made rather than the one it was asked for. Separately,
  both writers opened the author's CSV with `open(path, "w")` after reading it, so a kill mid-rewrite
  left a valid short file; both go through `atomic_writer` now, the append path copying the author's
  bytes through verbatim, and an AST walk pins it the way the enricher's sidecar guard does.

- **Ten builders wrote `release.json` in place, and `acmg build` its whole snapshot CSV**
  (`just-dna-enricher`; no schema change). The nine spec-dir sidecar writers have been guarded since
  S66; the builders were not, and the three newest (`mane`, `drug_labels`, `strchive`) had adopted
  `atomic_write_text` while the ten older ones kept `write_text` — the next builder would inherit
  whichever neighbour it copied. A truncated `release.json` is at least invalid JSON that
  `read_release` degrades to `None`; a truncated ACMG CSV parses cleanly and is simply short, so
  `verify_acmg_sf` would have reported a gene as "not on the list" with nothing failing. Every
  builder text write goes through `atomic_write_text` / `atomic_writer` now, and the guard walks
  every `*_build.py` by AST rather than a hand-kept function list.

- **The lookup's refusal map was read with a default that is itself a member** (`just-dna-enricher`,
  latent; no output change). `_advisory` read `_REFUSAL_BY_COLUMN.get(column, "redundancy_bearing")`,
  so the next advisory column would have been handed the mildest refusal silently, where
  `identity_bearing` may be the right one, and every output assertion would have passed against it
  (`@lookup-with-a-default-hides-a-new-member`). Indexed strictly now — an unknown column is a
  `KeyError` at the call — and a test walks every `_advisory` call site by AST to assert the
  advised columns are a subset of the map's keys and the map's values are members of
  `REFUSAL_REASONS`. The two entries nothing advises on yet (`gene`, `trait_efo_id`, since 0.5.0)
  are decisions recorded ahead of the lookup that would need them, and stay.

- **The readiness table was re-measured at `a6f31f8`** (INTEGRATION_0_7 § 5): suite 4311/0, lint
  clean, corpus 16/16 with every digest identical to the pre-audit compile, sweep gate exit 0, the
  0.6.6 client at 15/16 on the same one field — its previous row had rested on "nothing touched the
  manifest surface", which RM160 had already falsified. **`dist/` was rebuilt** from a detached
  worktree at that commit: the six artifacts it held were `741ec59` bytes under the 0.7.0 name and
  lacked twenty enricher modules added since. The tag is still the maintainer's.

## 2026-09-04 — the allocator reserved a number when you asked it for help

**Agent tooling only (`.claude/rm-next.py`), no package, no schema, no CLI surface.** Found while
clearing a stale `🔷 reserved` row that RM187 had left in `RM_TOC.md` after the item shipped.

- **Reserving was the default path, so an unknown flag reached it.** `main()` handled `--dry-run`,
  `--note`, `--release` and `--list` and let everything else fall through to `allocate()` — so
  `.claude/rm-next.py --help`, a flag the tool never had, claimed **RM189**, and one more typo while
  repairing it claimed **RM190**. Both numbers are spent (ids are never reused) and share one
  tombstone row in `RM_TOC.md` that names the cause rather than reading as two withdrawn items.
- **The repair**: a `KNOWN_FLAGS` set, a real `--help` printing the usage, and exit 2 on anything
  else. `--note`'s value is excluded from the flag scan, so a note may open with a dash.
- **Pinned by running the version without the guard**, the idiom the lock probe in the same file
  already uses: the unguarded copy reserves on `--nonsense`, the guarded one refuses and leaves the
  index byte-identical. Three tests on the argument surface, which had none — the tool had eleven on
  the lock, the tombstone and the anchor, and nothing on how it reads `sys.argv`.
- Recorded in AGENT_NOTES under `@an-index-is-not-an-allocator`, with the sentinel slip the repair
  passed through on the way (`else -1` made index 0 the exempt slot, so the first argument went
  unchecked — `None` is the sentinel that cannot collide with a real index).

## 2026-09-03 — a download that could not fail politely, and one body for eleven of them

**`just-dna-enricher` only, no schema change.** [RM187](ROADMAP_HISTORY.md#rm187--eleven-bulk-downloads-carried-one-body-in-eleven-copies-four-of-them-leaking-the-transport),
found by a real failure rather than an audit: NCBI closed the connection 180,927,542 bytes into a
193,427,450-byte ClinVar VCF during RM179's republish.

- **A flaky download was a traceback, not an outcome.** `download_clinvar_vcf` raised `httpx`'s own
  exception and `_rebuild_clinvar` catches `ClinVarBuildError`, so the lane could not report
  `built=False` — and it escaped `rebuild_lane` too, which in a full `cache rebuild` aborts every lane
  after the flaky one. Four of eleven builder downloads leaked; the other seven translated.
- **None of the eleven retried**, on the largest requests this tier makes, while every live client has
  had `attempt_floor` since RM42. They now share `net.stream_to_file`: atomic through `.part`,
  translated at the boundary, retried on `TransportError` (a status error is not retried — a 404 from
  a mistyped tag is the same 404 four times over), and restarted from byte zero per attempt.
- **Eleven public signatures are unchanged.** Each downloader builds its own return type from the
  `StreamedFile` it gets back, so the five existing return shapes all stay.
- **`constraint_build` gains the error type it never had** — the reason its download had nothing to
  translate into. `ClinVarUnavailable`, `ClinPgxUnavailable` and `ConstraintUnavailable` subclass
  their lane's error, so an existing `except` still catches them.
- **Two defects the sweep found:** `pubmind_build` was the one handler of eleven that left its `.part`
  behind on failure, and four of them computed a sha256 while streaming and only logged it.
- **Consumer-visible:** a failed bulk download now raises the lane's own type rather than an `httpx`
  one. If you catch `httpx.HTTPError` around these builders, catch the lane's error instead — the
  `httpx` exception is kept as `__cause__`.

## 2026-09-03 — what a publish may delete, and what it may stop describing

**`just-dna-enricher` only, no schema change.** Two policy decisions taken with the maintainer after
the published-artifact audit, and the code that enforces them. The premise being corrected is this
repository's own: `@snapshot-accumulates` had been read as *never delete*, and a HuggingFace dataset
repo is git-backed — a delete is a commit and a superseded revision still resolves. The risk was never
lost bytes; it is that a retired file goes on answering 200 to whoever still asks for it, and that a
sweep removes what nobody looked at.

- **A publish refuses to leave a sidecar undescribed**
  ([RM185](ROADMAP_HISTORY.md#rm185--a-publish-could-replace-a-releasejson-describing-bytes-it-was-not-carrying)).
  The general form of RM179: a snapshot's `release.json` describes every half the artifact carries, so
  a publish carrying one half replaces the whole description while add-never-delete leaves the other
  half as bytes nothing describes. `OrphanedSidecarError` now refuses that publish and names the file
  and the command that builds the missing half. **The guard reads the remote tree, not the remote
  `release.json`** — by the second bad publish the block was already gone while the sidecar was still
  there, so a guard interrogating the description would have passed it. `--dry-run` runs the same
  check and exits non-zero, because a rehearsal that skips what the publish refuses on is a different
  operation.
- **`cache prune` is new, and it is the only unnamed deletion route**
  ([RM186](ROADMAP_HISTORY.md#rm186--deletion-on-a-published-repo-by-declaration-or-by-asking-never-as-a-side-effect)).
  It names two kinds of remote file — one under `data/` that the lane's own glob excludes, and one a
  `LayoutShift` declares retired — and nothing else: `README.md`, `.gitattributes`, `release.json`,
  `LICENSE.txt` and sidecar directories are never candidates. Without `--yes` it reads, prints each
  file with its size and why it is nameable, and stops. Against the live repos it finds one candidate
  (`just-dna-seq/clinvar`'s 159 MB single-file `clinvar.parquet`, from before the per-chromosome
  split), six lanes clean, STRchive *n/a* — its snapshot is one JSON at the repo root, so there is no
  `data/` to be outside of, and "cannot look" is not "found nothing".
- **A layout change now carries its own migration** (same item). A change that retires a published
  file and introduces another declares a `LayoutShift`: *if the new spelling is absent from the repo
  and the old one is present, upload the new and delete the old.* The predicate is over the remote, so
  it fires once per repo and is a no-op afterwards, and it rides the upload's own commit as
  `delete_patterns` — the arrival and the removal are one commit, with the retired name in the commit
  message. This is the only deletion a publish performs.
- **The per-lane file globs became a registry** (same item). `cache prune` asks what a repo carries
  that its lane is not made of, which can only be asked by lane, so `SNAPSHOT_FILE_GLOBS` is now the
  one place each pattern is spelled and the `ensure_*` closures read it — the provisioner and the
  pruner cannot come to disagree about what a snapshot is. Walked by test against the publishable
  lanes.
- **Operator-visible:** one new command (`cache prune`), and a publish can now refuse where it used to
  proceed. No parquet column, model field or vocabulary member changed. Nothing was deleted from any
  published repo by this work.

## 2026-09-03 — a recompile question with no lower bound, and a registry missing one attribute

Two consumer reports from the same preview build against the uncut 0.7, both answered the day they
arrived; no schema, parquet or manifest change in either.

**`just-dna-enricher`.** [RM184](ROADMAP_HISTORY.md#rm184--cache_lanes-published-every-attribute-of-a-lane-except-the-variable-that-steers-it), from
[S89](CONSUMER_SUGGESTIONS_HISTORY.md#s89--cache_lanes-publishes-every-attribute-of-a-lane-except-the-environment-variable-that-overrides-it): **`CacheLane.env_var`** names the variable that
overrides a lane's location — the one attribute of a lane that was still a string literal inside its
resolver, so three consumers were hand-keeping fourteen names. The literals are now
`locations.<LANE>_CACHE_VAR` constants read by both the resolver and the registry, beside
`CACHE_BASE_VAR`, the shared base no lane owns; pinned on behaviour per lane and by an equality over
every `JUST_DNA_*` string the module declares. `str`, not optional — every lane has one.

**`just-dna-format`.** [RM183](ROADMAP_HISTORY.md#rm183--needs_recompile-crashed-on-the-one-input-a-registry-is-most-likely-to-hand-it-an-unstamped-compiler-version),
from [S88](CONSUMER_SUGGESTIONS_HISTORY.md#s88--needs_recompile-raises-attributeerror-on-the-one-input-it-is-most-likely-to-be-handed-a-manifest-that-stamped-no-compiler-version) — a consumer reading § 2.8 before adopting it.

- **`needs_recompile(None, current)` answers unknown instead of raising `AttributeError`.**
  `Compilation.compiler_version` is `str | None`, so a manifest stamping nothing is well-formed and a
  registry walking manifests it did not produce will meet one. `None`, `""` and whitespace now answer
  alike: every axis `None`, `complete=False`, `compiled_under=None`, `span=(None, current)`.
- **A present but unreadable stamp still raises, and the refusal quotes the whole stamp.**
  `just-dna-compiler 0.6.6 (marketplace-server)` was refused as `'(marketplace-server)'`; it is refused
  as itself now. Absent is unknown, malformed is a caller's bug — two states, not one.
- **Two fields widened**: `RecompileAnswer.compiled_under` and `span[0]` are `str | None`, `None`
  only where the call used to crash.

## 2026-09-03 — the published artifacts, audited: two lanes that could not describe themselves

**`just-dna-enricher` only, no schema change.** An audit of every artifact this project publishes to
HuggingFace — nine snapshot repos and the module repo — pulled each publishable lane into a scratch
cache and read what actually arrived. Every lane is current against its source and every published
module verifies byte-for-byte against its own manifest; what the audit found was two lanes that could
not state what they held, and one of them had been publishing a false description.

- **A ClinVar rebuild builds the citations half too, or reports failed**
  ([RM179](ROADMAP_HISTORY.md#rm179--the-clinvar-rebuild-built-one-half-of-a-two-half-artifact-and-published-its-provenance-over-the-other)).
  A ClinVar snapshot is two halves on two cadences — the VCF and `var_citations.txt` — which is why
  `build_citations` merges a `citations` block into `release.json` rather than writing its own file.
  `_rebuild_clinvar` built the VCF half only, and `release.json` is written by that half, so
  `cache rebuild clinvar --publish` uploaded a citations-free provenance over a repo whose sidecar it
  had not replaced. The publisher adds and never deletes, so the sidecar outlived its own description:
  the published snapshot carried **records from 2026-08-29 beside citations from 2026-06-27** and said
  nothing about it. Both halves now, or `built=False` with no `out_dir` — and `--publish` uploads only
  on `built is True`. **Operator-visible:** a fully offline `cache rebuild --only clinvar --source
  clinvar=<vcf>` now reports failed instead of producing that snapshot, because the citations file is a
  separate ClinVar download. The published repo still needs a citations rebuild off 2026-08-29; this
  stops the next bad publish, it does not repair the last one.
- **`cache status` names ClinVar's release instead of printing a blank**
  ([RM182](ROADMAP_HISTORY.md#rm182--cache-status-named-the-release-of-every-snapshot-except-the-one-that-moves-weekly)).
  The reporter labelled a lane with `release.json`'s `dataset`; eleven builders write it and
  `clinvar_build` writes `clinvar_file_date`, so the one lane that refreshes weekly was the only one an
  operator could not read a release off. `CacheLane` gains `release_label`, defaulting to the `dataset`
  reader, with ClinVar's set to `clinvar_dataset_label` — the function `clinvar_draft` and
  `clinical.tautology_reason` already share, so there is one spelling of the label rather than two. The
  override set is asserted as an equality over the registry. **Consumer-visible:** one more populated
  column in `cache status` output; no parquet column, model field or vocabulary member changed.

## 2026-09-03 — an overlay's reason was part of its content identity

**`just-dna-format` + `just-dna-compiler`, no parquet column, no vocabulary member, and no published
signature moves.** [RM180](ROADMAP_HISTORY.md#rm180--an-overlay-rows-provenance-was-inside-content_signature-and-rewording-a-reason-minted-a-new-content-identity), from
[S87](CONSUMER_SUGGESTIONS_HISTORY.md#s87--an-overlay-rows-reason-prose-is-inside-content_signature-and-fixing-a-typo-in-it-mints-a-new-content-identity) — a consumer building a preview against the uncut 0.7,
decided with the maintainer before the cut because the window in which it moves nothing is the release.

- **`overrides.csv`'s `reason`, `decided_by` and `decided_at` are outside `content_signature`.**
  Rewording a reason is a patch, as a README caveat is (S25); changing the value an override writes is
  still a new identity. They stay in `overrides.parquet`, `manifest.inputs`, the verification binding
  and `artifact.digest`, which all still move.
- **The mechanism is a field marker, not `exclude=True`.** `base.OUTSIDE_CONTENT_IDENTITY`, walked by
  `content_identity_exclusions`, read only by `integrity.content_signature`, so `model_dump()` stays
  complete for every writer. The stamped-column idiom was probed first and emptied `reason` in
  `draft._authored_dump` and the enricher's overlay writers — a drafted row the model then refuses.
- **Filed, not built**: [RM181](ROADMAP.md#rm181--a-byte-digest-that-moves-beside-intact-signatures-says-something-changed-and-not-what-and-provenance-has-no-shift-tracker) — a byte digest moving beside intact
  signatures says *something* changed and not what, and provenance has no shift tracker of its own.
  The maintainer's note for the 0.8 digest-coverage review.

## 2026-09-02 — a cache roster that could not be walked, and the three lanes it lost

**`just-dna-enricher` only, no schema change.** [RM176](ROADMAP_HISTORY.md#rm176--eleven-builders-three-stages-each-and-the-roster-that-was-supposed-to-name-them-was-a-list),
from the maintainer's question: do all the caches we build have a common rebuild endpoint, and does
each have download, build and upload? No — and the three gaps were one defect, a roster that was a
four-tuple list inside `cli.py` rather than something a test could walk.

- **`cache status` reported nine caches on a machine that has twelve.** `acmg_build`,
  `strchive_build` and `drug_labels_build` existed with no roster entry, and `cache pull` refused all
  three as unknown names. The roster is `caches.CACHE_LANES` now, walked against the `*_build`
  modules on disk in both directions.
- **The same three had no resolver, so the flagless path never found them.** ACMG's fell through to
  scraping NCBI's page, which serves **v3.2** while the built snapshot holds v3.3 — a correctly
  authored row reported as wrong. The other two skipped themselves with `no_reference` about a
  snapshot sitting in the cache directory. Each now resolves through
  `$JUST_DNA_ACMG_CACHE` / `$JUST_DNA_STRCHIVE_CACHE` / `$JUST_DNA_DRUG_LABELS_CACHE` or the shared
  base, and the tests assert the **call** rather than the resolver.
- **Three lanes had the licence to publish and no way to.** New: `strchive publish` (MIT),
  `clinpgx publish-labels` (CC BY-SA, its own repo because the two ClinPGx archives do not refresh in
  lockstep), and `ensure_civic_snapshot` / `ensure_strchive_snapshot` /
  `ensure_drug_labels_snapshot`. **The three repos do not exist on HuggingFace yet** — the first
  publish creates each, and until then `cache pull` says so.
- **`cache rebuild` is the one endpoint over eleven builders**, with a driver at
  `scripts/rebuild-caches.sh`. It calls the same `download_*`/`build_*` the per-lane commands call, so
  those stay and nothing forks. Its outcome is **three-valued**: ACMG needs an Elsevier workbook,
  PharmVar a personal key, CIViC a pinned release, Ensembl is built by just-dna-pipelines — all print
  as *not run* with a reason, and the exit code counts only real failures. Every lane builds into
  `<base>/<lane>/`, never in place over a live cache.
- **`publish_reference_snapshot` derives its allowlist from the plan.** The pattern list and the file
  list were two statements of one thing, which is how `citations/` and `LICENSE.txt` each went a
  release printed-in-the-dry-run and dropped-on-upload. `plan_reference_snapshot` also takes a
  `payload` filename now, because two snapshots hold no parquet at all.
- **A repo nobody has created yet is absent, not failed.** Five of the snapshot repos have never
  been published, and both provisioners were letting the transport's own error reach `cache pull`'s
  blanket handler — so the command that provisions a deployment exited 1 on a fresh machine because
  a snapshot had never been uploaded. `SnapshotNotPublished` is its own type now, printed in yellow
  and not counted; a download that *breaks* still fails and still exits 1.
- **Two credentials were not being read from the `.env`,** found by an operator asking whether the
  new endpoint handles one. `$PHARMVAR_API_KEY`: the rebuild guard read `os.environ` directly to
  decide *no key configured* versus *a key that failed*, while `PharmVarClient` loads the file before
  reading the same variable — so a key living only in a `.env` was visible to the builder and
  invisible to the guard, and the lane reported "no key" and never built. `$HF_TOKEN`:
  `upload._hf_api` called `get_token()`, which reads the real environment and the hub's own token
  file and neither is a `.env`, so a publish refused outright. Both load at the point the credential
  is read now; an exported variable still wins.
- **Absent and exported-empty are two states.** `load_env` uses `override=False`, so `export FOO=`
  is strictly stronger than `unset FOO` — an empty variable is *present* and the `.env` cannot
  replace it. Both credential refusals name which state they are in and give the matching remedy;
  the empty one says `unset`.
- **`cache prepare` is the command a deployment wants,** and the complement of `cache pull`. It
  leaves the machine with every cache it can have: pulls what is published, **builds the four that
  are not** — PharmVar, PubMind, MANE and ACMG, each unpublished for a recorded reason — so a machine
  that only pulled is no longer four caches short with the checks reading them silently skipping. The
  route is a property of the lane, never a flag. A present cache is left alone, so it is idempotent
  and cheap to re-run; a built lane is staged beside its target and moved across, never written into
  a live cache directory.
- **A Python counterpart for both loops:** `caches.prepare_caches()` and `caches.rebuild_caches()`,
  returning one outcome per lane in registry order. `PrepareOutcome.route` says **which route
  answered** — `present` / `pulled` / `built` — because a deployment auditing its caches has to tell
  a snapshot it fetched from one it made, and `release.json` names the release but not the route.
  `caches.CACHE_LANES` is the registry itself: read it instead of hard-coding which snapshots exist.
- **`cache rebuild --only acmg` needs no `--source` from a checkout.** `assets/acmg_sf_v*.xlsx`
  travels with the repository and is found by walking up from the working directory; a glob rather
  than a pinned filename, because the list is versioned and a constant would stop finding it the day
  v3.4 lands. `assets/` stays out of the wheel, so a `pip install` is unaffected and still supplies
  its own copy — the workbook is Elsevier supplementary material.
- **`cache rebuild --source lane=path` is validated up front** and expands `~`. A mistyped path used
  to reach the lane's builder as a bare `[Errno 2]`, and `acmg` is the last lane in the registry, so
  that arrived after every other lane had already downloaded.
- **Consumer-visible:** `cache status` output gains three rows and names each lane's real build
  command (it composed `f"{name} build"`, which named two commands that do not exist), and
  `cache pull`'s exit code no longer reflects an unpublished repo. No parquet column, model field or
  vocabulary member changed, and builder-only dependencies were already `[dev]`-only.
- **Every builder now writes under `data/repro/<lane>/` when the operator names nowhere, and the
  rule is derived rather than restated**
  ([RM177](ROADMAP_HISTORY.md#rm177--nine-builders-wrote-their-snapshot-beside-pyprojecttoml-because-the-rule-that-forbade-it-was-prose),
  `just-dna-enricher` only, no schema change). *"Nothing a command generates goes in the repository
  root"* has been the rule since `civic reproduce` needed its own `.gitignore` line — and it was
  prose, so **nine `--out` defaults drifted past it**: `civic`, `clinvar`, `pubmind`,
  `gnomad_constraint`, `mane`, `strchive`, `acmg_sf`, `mitomap`, `mitomap_miss`, each a bare relative
  name that dropped a snapshot directory beside `pyproject.toml`. Four more builders (`clinpgx build`,
  `clinpgx build-labels`, `cpic build`, `pharmvar build`) required `--out` with no default at all,
  which is how the docs came to tell an operator to write `--out ./clinpgx` into the root. One
  `locations.repro_out` now spells it, and an **AST walk over the CLI** asserts no `--out` default is
  written inline — so the next builder inherits the rule instead of repeating it. `cache rebuild`
  keeps `data/caches/`, named the same way. **`civic reproduce` moved** from `data/repro/civic` to
  `data/repro/civic_reproduce`, since `civic build` now takes the plain name. Callers passing `--out`
  are unaffected.
- **The `.claude/skills/create-module/` authoring skill is deleted.** It was the dogfooding
  predecessor of `just-module-creator`'s `/create-module` and stage skills, was never invoked, and
  had become a third command-surface table to keep in step with `--help`. Authoring guidance is that
  plugin's; this repository documents the format. Recover the wording from git history
  (`git show dffa03f:.claude/skills/create-module/SKILL.md`) if a rule in it turns out to have lived
  nowhere else.
- **A failed optional fetch no longer leaves a 0-byte `LICENSE.txt` in the cache, and a blank licence
  pins nothing**
  ([RM178](ROADMAP_HISTORY.md#rm178--a-failed-optional-fetch-left-a-0-byte-licence-in-every-pulled-cache-and-an-empty-licence-pins-the-empty-string),
  `just-dna-enricher` only, no schema change). `HfFileSystem.get` opens the destination for writing
  before it resolves the remote path, so `cache pull` created a phantom licence file for every snapshot
  whose repo publishes none — **four of the nine published ones** (clinvar, gnomad_constraint, cpic,
  mitomap) — and a re-pull of a repo that had dropped the file **truncated a good local copy**. Both
  verified against the live hub. The fetch now stages through `.part` like every other download in that
  function. **An empty licence file is not a smaller absence**: absence leaves `license_sha256` null and
  warns, while an empty file used to pin `sha256:e3b0c442…b855`, the hash of the empty string — so blank
  now normalizes to `None` at the sink (`SourceTerms.row`), with `read_license` answering `None` for a
  present-but-blank archive member and `clinpgx_draft` keeping its own check for the warning it owes.
  **Consumer-visible:** none — no parquet column, model field or vocabulary member changed. An existing
  cache's 0-byte `LICENSE.txt` is inert and is not deleted for you.
- **MITOMAP is two more lanes, and one of them is derived from the other two**
  ([RM171](ROADMAP_HISTORY.md#rm171--mitomaps-curated-mtdna-tables-adopted-as-the-increment-they-carry-over-clinvar),
  `just-dna-enricher` only, no schema change). `mitomap build` cuts the source's published `pg_dump`
  into a parquet snapshot — both curated mtDNA variant tables, because the repository's one mtDNA
  module draws from `rtmutation` and neither of its variants is in `mmutation` — and `mitomap miss`
  joins it against the ClinVar chrMT parquet to publish **the increment MITOMAP carries over the
  cache**, never the rows both already have. `draft-panel --source mitomap-miss` appends the rated
  half of that increment to `variants.csv` and `studies.csv`. `CacheLane` gains `parents`, empty for
  the twelve lanes that shipped yesterday, and a child whose parents are not on disk is `built=None`
  naming which — never `False`, and never an empty increment, which would be the strongest possible
  claim about a source derived from a comparison that never ran. The child pins both parents in its
  `release.json`, so a ClinVar rebuild without a child rebuild is detectable, and the drafter says so
  rather than refusing. **Nothing hardcodes a diff**: the number the item was filed about ("sixteen
  new expert-panel calls") is derived on every rebuild, and against the ClinVar of the build's own day
  it is six rather than sixteen — thirteen of the sixteen are deletions MITOMAP writes right-anchored,
  which need an rCRS base at `position-1` that Principle 2 forbids these tiers from fetching, so they
  are counted as unmintable instead. MITOMAP's confirmation token is never mapped onto `clin_sig`
  (the source states it is not an assignment of pathogenicity) and neither is its undocumented
  `[VUS*]`; the five documented ClinGen mtDNA VCEP abbreviations became keys in the one shared
  normalizer, so `normalize_clin_sig("LP")` and `normalize_clin_sig("Likely_pathogenic")` are the same
  answer. `MITOMAP_TERMS` is CC BY 3.0 written as a **floor**, with commercial and clinical use stated
  rather than inferred, so the compile gate does not fire. **A drafted row's `genotype` is a
  placeholder** — MITOMAP's `homo`/`hetero` are literature-presence flags rather than a called
  genotype — so a module drafted from this source does not compile until a human writes those cells,
  and the draft prints one worklist line per row with the flags the source did publish.
- **Consumer-visible, second half:** `draft-panel --gene` is optional under `--source mitomap-miss`
  (the increment is asked for as a whole) and still required for the other three sources; a lane name
  may be written with a hyphen anywhere one is taken (`--only mitomap-miss`, `--source mitomap-miss`)
  and the declared underscore member is what is stored. `cache status` gains two rows.

### The citations ten CIViC records carry and no dated file can reach ([RM160](ROADMAP_HISTORY.md#rm160--the-citations-ten-civic-records-carry-are-published-on-one-surface-and-it-is-the-one-nothing-read))

**All three packages.** `just-dna-format` gains two optional `studies.csv` columns; the compiler
carries them through; the enricher gains a client, a command and a check. Additive throughout — a new
optional column and a new verification-check member are both minor-legal, so this fits the uncut 0.7.0.

- **`civic citations <spec>` recovers what the builder cannot see.** RM169 widened the CIViC snapshot
  as far as a dated file goes, and the wider basis is a VCF — which needs a POS. CIViC publishes no
  GRCh37 coordinate for a variant it names as a class of event or a legacy notation, so the submitted
  evidence on those records is on the GraphQL API and nowhere else. Ten records' citations were
  unreachable; one of them is variant 1955, whose only reachable evidence for the numbering convention
  its identity turns on is EID 9969 (PMID 12202531, free full text).
- **`civic build` and `civic reproduce` are untouched.** That is the decision, not a side effect: the
  published snapshot keeps its byte-reproducibility contract and does not grow. Hashing an API capture
  as a build input was available and not taken — it keeps the *word* reproducible while changing what
  it is reproducible against. The read is **one request per variant by construction**, which is why it
  fits a command an author runs and would not fit a builder.
- **`StudyRow.confidence` / `confidence_unit`** (optional, 0.7.0): how far the citing source stands
  behind an evidence link, in **its own units, unconverted**. CIViC's `accepted` and `submitted` are
  the case — a module holding both must not render them as the same row — and there is no house grade
  for "an editor signed this off". A `confidence` with no `confidence_unit` is refused at the model,
  the way `ClinSigAuthorityCallRow` already refuses it. `studies.parquet` gains both columns; a module
  that fills neither hashes exactly as before.
- **`evidence_status_currency` joins `VALID_VERIFICATION_CHECKS`**, emitted by `enrich`. It re-asks
  CIViC about every citation the module recorded from the API and reports what has moved — a status
  accepted or rejected since the draft, or a citation added since. **Warns in both modes and escalates
  in neither**, because a source re-curating its own evidence is not an authoring error, and it is
  deliberately not `dataset_currency`: that one asks which release a table came from, this one asks
  whether a per-item judgement has moved.
- **The pin is on the `SourceRow`, at the `literature` layer.** Every drafted row records when the API
  was asked and on what basis (`dataset = civic_api:status=ALL`), rather than a timestamp in each
  `conclusion` — a moment is not a claim about a variant. `(civic, annotation)` stays the snapshot
  drafter's row: a second surface of one source may not claim the lane's slot.
- **Withholding, three ways.** Rejected evidence is not drafted (counted, never silently dropped); a
  paper whose live items disagree about their status gets its confidence withheld rather than picked;
  a non-PubMed `citationId` withholds rather than becoming a `pmid`. `--offline` records every subject
  as not-asked and writes nothing — never `ran, findings=0`.
- **Consumer-visible:** two new `studies.parquet` columns, one new `verification.checks` member, one
  new command. Nothing was removed, promoted to required, or retyped.

## 2026-09-02 — two records that contradicted themselves, and a header a draft could not write into

**`just-dna-enricher` + `just-dna-compiler`, no schema change.** Three defects, each found by a probe
that was measuring something else, plus the probe round behind RM170.

- **`release.json` declared the accepted basis while recording the wider one.** RM169 added
  `--submitted` and every derived field moved with it — `status_basis`, `status_counts`,
  `vcf_evidence`, the per-row `evidence_status` — but `notice` stayed a literal, so a snapshot built
  on the wider basis published *"every row of which is status 'accepted'"* beside
  `status_basis: accepted+submitted` and 642 submitted rows. **A consumer quoting the notice was
  quoting a false sentence.** Derived from the basis now, with the counts it read.
- **A partial draft into a header that predates a column crashed.** `append_partial_rows` re-rendered
  the existing rows against the model's **full** field list and then wrote them under the file's
  narrower header, so `csv.DictWriter` raised a bare `ValueError: dict contains fields not in
  fieldnames`. `draft-repeats` into the shipped `htt_repeat_expansion` example hit it on `pmid` and
  `measure_tiling`. The header now grows by exactly the columns the batch fills, settled before
  anything is rendered — the rule `append_rows` already had.
- **[CONTRADICTION_CORPORA](probes/CONTRADICTION_CORPORA.md)**, the RM170 probe: both corpora measured
  before either is designed against. **No refutation in CIViC that stands against a claim is
  accepted** — so that finding's subject count is 0 on the accepted basis and 3 on the wider one, and
  a hint that does not state the basis cannot be honest. Four adopted sources publish this shape,
  three already land it, and **STRchive's is dropped at parse**. Filed **RM174** out of it: a
  combination-genotype refutation reaches the parquet as two single-variant rows because the row
  builder stamps the variant's profile over the evidence item's.
- **Two probes landed, and each replaced the entry that asked for it.**
  [MITOMAP_STATUS](probes/MITOMAP_STATUS.md) (RM171): `status` is a **two-token grammar**, not 29 free
  strings — base × optional bracket covers 568 of 602 — and **both positions are documented**, the
  bracket explicitly as a **ClinGen mtDNA VCEP rating**. So mapping the bracket is a normalization, not
  a curation decision; but **120 of the 136 bracketed rows are already in the ClinVar chrMT snapshot,
  all as `reviewed_by_expert_panel`, 119 agreeing**, leaving 16 new calls. The base half must *not* be
  mapped: MITOMAP states it is not an assignment of pathogenicity. Also: the sibling `rtmutation` holds
  both variants of the repo's only mtDNA module, and `mmutation` holds neither.
  [rm170_kleene](probes/rm170_kleene.md) is RM170's design record.
- **RM174 rewritten on a phase measurement, and RM28 gains its first corpus entry.** EID 8721's own
  description reads *"heterozygous compound mutation"* — the two variants are **in trans**, and a
  haplotype is *cis*, so `HaplotypeRow` would assert the opposite of what the source observed. CIViC's
  profile grammar is boolean and counted: **209 multi-variant of 1,964 — `AND` 141, `OR` 72, `NOT` 1**,
  nested. Both of RM28's surviving arguments (economy in trans, open-world negation) appear there with
  instances. The stamp defect stays RM174's; the representation is RM28's and stays parked.
- **RM160's shape decided (unbuilt): read `SUBMITTED` at `enrich` time.** `civic build` /
  `civic reproduce` keep byte-reproducibility and the snapshot does not grow.
- **RM174's stamp half shipped: a row names the profile its evidence item actually belongs to.** A
  combination-genotype claim reaching the builder through the VCF was fanned out into one row per
  variant, each stamped with *that variant's* profile — so the parquet stated, once per variant, that
  a two-variant claim was a single-variant one. `evidence_molecular_profile_id` and
  `evidence_molecular_profile_name` now ride beside the join key on every row (the key has to stay the
  variant's own profile or the row does not join), a composite is the inequality of the two ids, and
  `release.json` carries `composite_profile_rows`. The name is null on a TSV-sourced row because that
  file publishes none. **The representation question is not touched** — 8721 is a claim about two
  variants *in trans*, `HaplotypeRow` is *cis*, and no brick holds it; that is RM28's and stays parked.
- **RM170 shipped: an authored direction beside a refutation the source published.** `Does Not
  Support` was already withheld rather than negated — but a variant CIViC *supports* and *also* rebuts
  still got a `risk` row drafted, and nothing then said the rebuttal existed. `contested_variants`
  cannot see it (a refutation enters no camp, so that counter is correctly 0 on every basis). Now
  `draft-panel --source civic` names the variants it wrote such a row for, and `enrich` folds in the
  new **`published_refutation`** check whenever a CIViC snapshot resolves, so a hand-authored module
  meets the same sign. Two finding codes — `refutation_beside_claim`, `refutation_without_claim` —
  because they are two sentences; they key the record's `detail` rather than joining the compiler's
  `VALID_WARNING_CODES`, which a compile restates as `verification_findings_recorded`. **Warns in both modes, escalates in neither, repairs nothing.**
  Consumers pinning `VerificationRecord.check` should add the member. The record names its
  `status_basis` on every run including the empty one: every such pair in CIViC rests on submitted
  content, so on the `accepted` basis the class is empty by construction.
- **RM173 closed, and RM175 opened: the PGx lane reads a retired filename.** The entry's premise was
  replaced twice in one day. First: `clinicalVariants.zip` is not a third source — **96.3% of its
  5,190 rows are already in the archive the lane reads**, and its `type` column is
  `Phenotype Category` with a different separator. Then the maintainer's investigation
  ([CLINPGX_ARCHIVES](probes/CLINPGX_ARCHIVES.md)) replaced the 13-month gap that finding ended on:
  the 15-column table was **renamed** to `summaryAnnotations.zip` when PharmGKB became ClinPGx on
  **2025-07-29**, and `clinicalAnnotations.zip` is a frozen S3 object last written 24 days before that
  post, on no downloads page, still answering 200 — **and, until the rebuild two bullets down, this
  lane's default**. So every
  `annotations.parquet` ever built here came out of the database as it stood 14 months ago.
  **RM175** is the rebuild: four member renames, one id column, no vocabulary or model change, but
  8 rows change `Level of Evidence` and every URL rehosts, so the digest moves. **A retired filename
  that still 200s is indistinguishable from a live one at the HTTP layer**, which is the durable
  lesson; and a no-JS fetch of any clinpgx.org page is the *Javascript Is Disabled!* shell, so it is
  no evidence about what the source lists.
- **RM175 shipped the same day: the PGx lane builds from `summaryAnnotations.zip` now, and refuses
  the retired archive by name.** The default URL, two member names and the id column moved
  (`summary_annotations.tsv`, `summary_ann_alleles.tsv`, `Summary Annotation ID`) with **no
  vocabulary member, no model field and no parquet column changed** — the other fourteen columns and
  `Phenotype Category`'s values are identical. **The guard is the item**: an archive carrying the old
  member names parses perfectly and yields a plausible fourteen-month-old parquet, so the builder
  reads the member names first and refuses the retired spelling with the rename, its date and the URL
  to use instead; a third arm answers for an archive that is neither. Both spellings live in one table
  the reader takes its names from, and the retired one is returned by nothing, so no path through the
  module can read a 2025 archive. **The data moved and the digest with it**: 16,087 → 16,117 snapshot
  rows over 5,190 annotations, 22 (annotation, genotype) keys gone and 52 new, 30 rows changing
  `evidence_level`, 120 `drugs`, and every shared row rehosting its `URL` — so a module drafted from
  this lane can see an evidence level move under it, which is the check working. The builder
  docstring's *"4,618 of 5,113"* is gone from all five live files, restated as a relationship rather
  than swapped for a fresh count. **Left unbuilt on purpose**: the three currency canaries the entry
  listed, each of which is its own design — nothing here would notice `summaryAnnotations.zip` itself
  going quiet.
- **MITOMAP's terms are read (RM171): CC BY 3.0**, commercial use and redistribution permitted,
  attribution required. Read from a Wayback capture because the live page is behind a Cloudflare
  interstitial; the CC BY-NC a search surfaces is the *article's* licence, not the database's.

## 2026-09-01 — the source-adoption round closes: regulator drug labels (RM166)

**`just-dna-enricher`, plus one `VALID_VERIFICATION_CHECKS` member.** Last of the five items
[PROPOSAL_0_7_PT2](proposals/PROPOSAL_0_7_PT2.md) decided, and with it **the whole 2026-09-01
source-adoption round has landed inside the uncut 0.7.0**: RM163, RM165, RM166, RM167 and RM168 built;
RM164 parked on a measured negative, spinning off RM171.

- **A `drugLabels.zip` builder beside `clinpgx_build`** — same cache, same payload-read `LICENSE.txt`,
  and **its own `release.json`** from its own `CREATED_*.txt`. ClinPGx's archives do not refresh in
  lockstep; `relationships.zip` was once a year newer than `clinicalAnnotations.zip`.
- **A regulator-label cross-check joining at two tiers.** Star-allele where the file supplies one,
  gene otherwise, and **the tier is part of the finding** — a gene-level agreement and an allele-level
  agreement are different claims and a consumer must be able to tell them apart.
- **It is five regulators**: FDA, Health Canada, EMA, Swissmedic, PMDA. The surface is named for the
  labels rather than for any agency, so adding a sixth is data rather than a rename.
- **A blank `Testing Level` is `unknown` and withholds** — about a third of the file states none, and
  reading that as `No Clinical PGx` would manufacture a negative regulatory claim.
- **New verification check `regulator_label_agreement`.** Consumers pinning `VerificationRecord.check`
  should add it; it warns in both modes and never escalates under `--strict`.
- **What did not ship, and closed instead:** the PGx lane gains no member outside its licence class by
  this route. ClinPGx is the same CC BY-SA + no-sale gate, and the FDA's own association table is 126
  rows of HTML with no stated terms. Diversifying that lane needs its own item, choosing candidates
  for their terms first.
- Noticed and filed rather than built: ClinPGx publishes at least twelve archives and this tier reads
  two of them.

## 2026-09-01 — the source-adoption round: literature coverage, and the tier that answered (RM167)

**`just-dna-enricher`, plus one `VALID_VERIFICATION_CHECKS` member. Writes no authored row at all.**
Fourth of the five items [PROPOSAL_0_7_PT2](proposals/PROPOSAL_0_7_PT2.md) decided.

- **`just-dna-enricher litvar coverage` asks LitVar2 which papers name a module's alleles**, and
  records **which tier could answer**: allele-resolved, position-only, absent, or `unchecked`. The
  distinction is the point — APOE rs429358's position node carries 3,945 papers and its allele node
  328, so an answer that did not name its tier would understate that locus twelvefold.
- **It writes no row.** A PMID list per variant is not a table kind, so the pass reports and attests
  and changes nothing in the spec directory. That was the entry's pre-authorised outcome.
- **New verification check `literature_coverage`.** Consumers pinning `VerificationRecord.check`
  should add it.
- **The bound ships with it, in the lane's own documentation**: LitVar answers *which papers discuss
  an already-identified allele*, and does not answer *which allele a name meant*. Measured against the
  two CIViC legacy insertions, it returns no node for any of their four candidate alleles.
- **`clingen_allele.AlleleIdentity.unanchored` is now populated on a `resolved` result too.** It was
  computed and then discarded whenever the registry also served an rs-number, so a caller wanting the
  allele rather than an identity got nothing — every PALB2 indel read as incomparable. A consumer
  reading `unanchored` only under `outcome == "needs_anchor"` is unaffected.
- Terms: NCBI publishes a policy rather than a licence, so every gating axis is `None`. A module
  carrying LitVar-derived findings records unknown terms rather than permissive ones.

## 2026-09-01 — the source-adoption round: STRchive, checked and drafted by column (RM165)

**`just-dna-enricher`, plus one `VALID_VERIFICATION_CHECKS` member. No authored column, no parquet
change, `just-dna-compiler` untouched.** Third of the five items
[PROPOSAL_0_7_PT2](proposals/PROPOSAL_0_7_PT2.md) decided.

- **`repeat_alleles.csv` gains a source, split by column.** `just-dna-enricher check-repeat-bands`
  compares an authored band table against STRchive's and reports; `just-dna-enricher draft-repeats`
  drafts the identity half. New `STRCHIVE_TERMS` (MIT — the first candidate in this round with terms
  that are both established and permissive) and a `strchive` snapshot builder.
- **The bands are checked and never drafted, for a measured reason.** STRchive reproduces
  `htt_repeat_expansion`'s first two bands exactly, and gives FMR1 one `45–200` band where the module
  has `45–54` and `55–200` — losing 55, the premutation threshold. The finding names the missing
  boundary rather than reporting that two tables differ.
- **`pathogenic_max` is never written as `measure_max`.** A catalogue maximum is an observation, not a
  clinical bound; imported as one, an allele above it would match no bin at all and nothing would say
  so. It is reported as its own finding kind.
- **New verification check `repeat_band_agreement`.** Consumers pinning `VerificationRecord.check`
  should add it. It warns in both modes and never escalates under `--strict`.
- **The drafting provider writes no band column at any severity**, and a drafted row is gene, motif,
  trait and a placeholder conclusion — `RepeatAlleleRow` has no column for the coordinates,
  `locus_structure` or `ref_copies` the catalogue also publishes. That gap is RM65/RM87.
- Known and not fixed here: `just_dna_compiler.draft.append_partial_rows` crashes on any table whose
  header is narrower than its model, which reaches all four existing partial-row providers. Found
  while drafting into a real module, reproduced independently, filed rather than patched — this round
  changes nothing in `just-dna-compiler`.

## 2026-09-01 — the source-adoption round: the PGS Catalog becomes a registry (RM163)

**`just-dna-enricher`, plus two `VALID_VERIFICATION_CHECKS` members in `just-dna-format`. No authored
column, no parquet change, `just-dna-compiler` untouched.** Second of the five items
[PROPOSAL_0_7_PT2](proposals/PROPOSAL_0_7_PT2.md) decided.

- **`check-identifiers` asks a fourth registry.** `pgs_id` was the one authored identifier in the
  format nothing checked, on the column `PgsRow` is keyed by. New `pgs.py` client; the roster derives
  from `DRAFTABLE` the same way the other three do.
- **The verdict is read off the response body, never the HTTP status.** The Catalog answers `200` with
  `{}` for a never-assigned accession *and* for a malformed one, so the status carries no existence
  information. A consumer relying on `raise_for_status` to mean "this id is real" would be wrong.
- **The absence message names the typo reading first.** Only about a third of the accession range is
  assigned, so an unrecognised id is overwhelmingly never-assigned rather than withdrawn — the
  opposite weighting to the dbSNP message, and stated for the measured reason.
- **Two new verification checks**, `pgs_accession_currency` and `pgs_metadata_agreement`. Consumers
  validating `VerificationRecord.check` against a pinned vocabulary should add both.
- **`PGS_TERMS` is a floor, not the terms.** Each score record carries its own `license`, and the
  values are not variations on one licence: most generic, some academic-research-use-only, some CC0.
  The per-score string overrides the constant in that score's `SourceRow`. **A module naming an
  academic-use-only score is now refused by the compile gate by name** — if you have such a module, it
  will stop compiling under a commercial `declared_use`, and that refusal is correct.
- **Drift is checked over `training_ancestry` and `training_cohort` only.** `match_rate_floor` and
  `research_tier` are author judgements the Catalog does not publish, so there is nothing to compare
  them against.
- **Currency comes from `/rest/info`**, added as `currency.default_probes`' second member, so
  `--verify-datasets` now covers this source.
- Known gap, recorded rather than fixed: a `pgs.csv` drift finding **cannot** be answered in
  `overrides.csv` — the overlay applies to derived tables and `pgs.csv` is authored.

## 2026-09-01 — the source-adoption round: MANE becomes a cache (RM168)

**`just-dna-enricher` only; no schema change, no new authored column, nothing in `just-dna-compiler`.**
First of the five items [PROPOSAL_0_7_PT2](proposals/PROPOSAL_0_7_PT2.md) decided, all landing inside
the uncut 0.7.0.

- **`just-dna-enricher mane build` — MANE is a source now, not a sentence in a probe document.**
  `CIVIC_IDENTITY_PROTOCOL` § 3b pinned a numbering frame with a file "downloaded once and cited";
  it is now a cache with a location, a recorded release and a currency check, like every other
  reference table here. New: `MANE_TERMS`, `$JUST_DNA_MANE_CACHE` / `default_mane_cache_dir` /
  `resolve_mane_reference`, `mane_build.py`, a `mane` sub-app, a `cache status` row.
- **Three files, under 1.2 MB together.** The summary (19,437 rows), `changed_select_accessions` (120
  rows) and `protein_coding_genes_not_in_mane` (222 genes). The second is the currency check and ships
  in the same pass deliberately — a cache without the thing that notices it going stale is the defect
  the item was about.
- **`release.json` is copied from the source's own `README_versions.txt`**, so it carries the MANE
  version, the NCBI RefSeq annotation release *and* the Ensembl release — two of which appear in no
  filename.
- **`MANE_status` is a column and is never collapsed.** 74 of 19,437 rows are MANE Plus Clinical, and
  CDKN2A carries two rows with different CDS numbering. A consumer reading one row per gene would not
  see it.
- **`Update_Affects_CDS` is carried as a tri-state.** Yes on 74 of the 120 changed accessions: a MANE
  Select change that moves the CDS moves every `c.` and `p.` derived in that frame.
- **The negative roster keeps its reasons.** 222 genes over a seven-member vocabulary derived from the
  file, so "MANE has no answer for this gene" is distinguishable from "nobody asked" — and
  `pending MANE review` is neither.
- **Terms are `None`, not permissive.** NCBI publishes a policy rather than a licence, so every gating
  axis is unknown; there is no `--use` flag, because a gate whose every answer is a skip is a flag that
  does nothing. Only NCBI's side was read — nothing is asserted about EMBL-EBI's terms for the same
  tables.
- **Scope is a transcript-identity aid, not HGVS generation**, and the lane documents its own bound:
  MANE is the default, not the answer. It makes CDKN2A's problem visible and is silent on RUNX1's.
- Two `--help`-parsing tests that had been failing every PR run since 2026-08-30 are fixed: Typer
  renders through Rich, CI sets `FORCE_COLOR`, and a coloured flag is not one token.

## 2026-09-01 — CIViC: the identity in a variant's name, and the basis in its own VCF (RM159, RM169)

**`just-dna-enricher` only; no schema change, no new column, nothing in `just-dna-format` or
`just-dna-compiler`.**

- **`civic build` places 33 variants it used to drop.** CIViC states an identity in a variant's `name`
  for records whose identifier columns are empty — `N150fs (c.448delA)`, `IVS2+1G>A`, `D1709N` — and
  those identities now ship as `civic_identities.CIVIC_NAME_IDENTITIES` and are emitted with
  `identity_derivation="curated_name"`. Coverage over the dated `01-Aug-2026` release goes from
  **237/290 variants (81.7%) to 270/290 (93.1%)** and from 474/533 rows to **507/533**;
  `unresolvable_identity` falls from 59 rows to 26.
- **`identity_derivation` gains the member `curated_name`.** Additive, and deliberately not folded
  into `rsid`/`grch38_hgvs`: those mean "the source stated this in the column for it". A consumer
  filtering on the vocabulary should add the member; one that ignores it sees the rows as ordinary
  placed rows, which they are.
- **`release.json` gains `curated_identities`** — `applied` / `superseded` / `renamed` / `absent`,
  every member present, summing to the table. `superseded` means CIViC has since published an identity
  of its own and the curated row stood down; it is also a free currency signal.
- **`civic reproduce` now reads 57 coordinates against the GRCh38 reference instead of 24**, still
  0 mismatches. Every hand-read allele is confirmed at its stated position by an unrelated service.
- Unchanged: the build is still offline and byte-reproducible from the dated TSV pair, and
  `allele_registry_id` is still CIViC's verbatim cell — the CAIDs the resolutions went through are
  provenance on the shipped table, not the source's statement.
- The procedure behind the identities is `docs/probes/CIVIC_IDENTITY_PROTOCOL.md`; the per-variant
  evidence and the classes that did **not** resolve are `docs/probes/CIVIC_UNRESOLVED.md`.

**RM169 — `civic build --submitted` and `civic reproduce --submitted`.**

- **The unreviewed majority is now readable from the dated release.** CIViC publishes
  `<date>-civic_accepted_and_submitted.vcf` beside the three TSVs, so no API read and no
  reproducibility bargain are needed — RM160 was filed believing otherwise. Opt-in:
  **507 rows on 270 variants → 1,149 on 397**, rebuild still byte-identical, refget cross-check
  **57 → 129 coordinates with 0 mismatches**.
- **New parquet column `evidence_status`** — `accepted` / `submitted`, CIViC's own word, unconverted.
  Present on every row; on the accepted basis it is uniformly `accepted`.
- **`identity_derivation` gains `vcf_csq`.** `VariantSummaries.tsv` is accepted-only as well, so 112
  of the 127 new variants have no row in it; their identity comes from the VCF's `CSQ` block through
  the same parsers and the same published identifiers. The member names the *file*, not the route.
  A consumer filtering on the vocabulary should add it.
- **`release.json` gains `status_basis`, `status_counts`, `vcf_evidence` and `unjoinable_submitted`.**
  `status_basis` is the field to read before comparing any count here with a count from anywhere else.
- Unchanged: the TSV pair is still primary (the VCF cannot carry a variant with no GRCh37 position,
  which is exactly the class RM159 resolved by name), and nothing is placed from the VCF's own GRCh37
  coordinate.

## 2026-08-28 — 0.7.0: the items PROPOSAL_0_7 decided

**Cut as 0.7.0** across all three packages and tagged `v0.7.0` at `2001215` on 2026-09-12; until the
tag this entry described the minor as still in progress, with its number decided and no tag,
and six replies (S75–S80) cited it as the record of that state. The tag is the record. Every item in this batch is additive
under Principles 3 and 8, and a new optional column is what sizes a release. The heading names `0.7.0`
because the proposal decided it per item, so unlike the 2026-08-24 batch below — which was also an
uncut minor when written and deliberately names no number — there is a version to write down here. The three
`pyproject.toml` files were bumped to `0.7.0` on 2026-08-31 and work kept landing inside this number
until the tag; the 2026-08-24 batch ships inside it too. Each entry below names the
packages it actually touched.

**The twelve entries dated 2026-08-31 are a batch of their own and are worth reading as one.** They are
the roadmap items that stood open against this release — RM103, RM108, RM110, RM117, RM136, RM137 and
RM138 — plus RM146 and RM150 from the same day's consumer reports, and RM151, which was filed and
built the same day as RM117's other half, and RM152, a consumer measurement that arrived carrying
no release class and acquired one when its probe was finally run, and RM154, which arrived from a
consumer report after the rest were built; all taken in one pass so 0.7 cuts with its own backlog
cleared rather than carrying it. Eleven are built; **RM138 is closed with its numbers measured and no
code changed**. **The items dated 2026-09-01 are deliberately outside that count** — RM155 arrived
from a consumer the next morning, RM156, RM157 and RM158 from sweeping its shape across the
tier, and RM161 from the pre-build gate run those four preceded; all five ship inside the same uncut
0.7.0. The batch stays the thing it describes rather than growing a member
whenever another item lands before the tag: the count is of the 2026-08-31 round, and the rule for a
later item is to date it and leave the number alone. Two things a reader should take from them together: `carried` costs
1.06× gzipped rather than the 1.84× raw the item was filed about, so **serve manifests compressed**;
and two derived values change — `gene_metrics.constraint_flags` and
`gene_validity.classifications` — which are **corrections**, so a moved signature there is the fix
arriving rather than drift.

- **RM161 — a release record's two halves are written at different times, and the second left the
  first behind.** *(`just-dna-format`; **additive** — two names into an existing list and one new test.
  No column, no vocabulary member, no signature moves.)* The pre-build gate run for this cut exited
  **1**: `gene_validity.superseded_count` and `identity.version_coerced_from` *"moved and the release
  record does not list it"*. Both are real manifest additions from the 2026-08-31 batch, both carry a
  `DeclaredChange` written the day they landed, and neither had reached `manifest_fields` — the two
  declarations went in at 06:52 and 07:04, after the measurement the list came from, and the readiness
  table recorded the gate green earlier that day. **The shape is the record's own construction**:
  `SweepMeasurement.as_record` produces the measured half with `declared` deliberately empty, which is
  exactly what makes the gate useful and also what lets a later item add its declaration and leave the
  measured list behind. Nothing in a checkout could notice — the gate needs the previous release
  installed and is a release-sequence command by design. The guard is an **asymmetry**: a declared
  *addition* must be listed, because a field that did not exist before moves wherever its block
  appears; a declared *correction* may be unmeasurable on the corpus, so `gene_validity.classifications`
  and `gene_metrics.signature` stay declared and unlisted and the gate keeps its existing *note* for
  the reverse. The record's `evidence` sentence already carried the current numbers, so only the field
  list was stale. After the fix: *"release record for 0.7.0 covers the measurement"*, exit 0. *(from
  the 0.7.0 pre-build gates)*

- **RM158 — the GWAS pass asked about one table's rsIDs, and the answer already existed in this
  package.** *(`just-dna-enricher`; **additive**, and **no schema change** — no column, no vocabulary
  member, no signature moves.)* `gwas._module_subjects` built its `(rsid, variant_key)` list from
  `variants.csv` while five authored models carry `rsid`, so a module whose rsIDs live in
  `haplotypes.csv` or `pharm_variants.csv` got no associations and no line saying none had been asked
  for — a spec carrying one `haplotypes.csv` row for CYP2C19\*2, which the Catalog has associations
  for, returned `[]` against the pre-fix code. **The third instance in one sweep, and the one worth
  reading**: the fix was already written. `enrich.Subject` and its collector exist for exactly this
  question — resolution read `variants.csv` alone until RM43, when a PGx module *"which by design
  carries no `variants.csv`"* enriched to an empty `resolution.csv` — and this pass, written
  afterwards, restated the narrow loop instead of calling it. So grep for the **question**, not for
  the bug. `_collect_subjects`/`_Subject` are now public (`collect_subjects`/`Subject`), since a
  private name is what kept the second caller from finding the first. `studies.csv` carries `rsid` and
  is deliberately not a subject: a study row references the variant it grounds, which the module
  already carries. Measured across the corpus before and after — `pathogenic_clinvar` 301,
  `hboc_palb2` 16, `mt_heteroplasmy` 2, `grch37_build` 0, identical lists — because `variants.csv`
  goes first in the collector and first occurrence wins, the precedence that stops a PGx row taking an
  identity a SNP row minted. *(from the RM155 sweep)*

- **RM157 — the gene set three passes take their scope from read one table while nine carry the
  column.** *(`just-dna-enricher`; **additive**, and **no schema change** — no column, no vocabulary
  member, no signature moves, and no ordering change, since `gene_metrics` sorts its rows by
  `(gene, dataset)` before writing.)* `gene_metrics.module_genes` built its list from `variants.csv`
  alone. It is not a report but the **scope** of the constraint-metrics pass, the gene-validity pass
  and the ClinGen dosage pass — all three call it — so a module whose genes live in its PGx tables had
  all three quietly do nothing: no rows, no findings, and no line saying a question had not been put.
  **Measured on this repo's own corpus**, where `cyp2c19_star_alleles`, `apoe_epsilon`,
  `cyp2c9_warfarin_grch37` and `hfe_compound_het` returned `[]` while naming CYP2C19, APOE, CYP2C9,
  VKORC1, CYP4F2 and HFE. Two things worth reading together: the workspace already held **two answers
  to one question**, since `pgx._module_genes` reads two PGx tables and nobody had put them side by
  side; and RM104 had patched the *symptom* — an `UnboundLocalError` on "any module with no
  `variants.csv`" — with that sentence sitting in a comment, describing the defect as a shape rather
  than asking why the list was empty. The set is now derived from the same registry walk the
  identifier roster uses, and a table that will not parse **refuses** here rather than being routed to
  `not_read`: a reporting surface may narrow, a scope may not. `IdentifierRoster` gained `read_errors`
  so the loader's own message survives into that refusal and `gene_validity`'s `variants.csv is
  invalid` diagnosis is unchanged. `pgx._GENE_TABLES` stays two tables — it decides whether the
  star-allele cross-check *applies*, which is a fact about that check's inputs. *(from the RM155
  sweep)*

- **RM156 — the roster RM155 widened was gated behind the one table it had stopped depending on.**
  *(`just-dna-enricher`; **additive**, and **no schema change** — no column, no vocabulary member, no
  signature moves. What moves is which modules the check runs on at all.)* Two gates in front of the
  widened roster were still keyed on `variants.csv`: `check_identifiers(spec_dir=)` loaded that table
  unconditionally and raised `variants.csv is invalid: ... not found`, and `check-identifiers`
  returned *"no variants.csv — nothing to check"* one call earlier and hid it. The table has never
  been mandatory, and **four of the nine tables carrying `gene` are the PGx kinds a module is built
  entirely out of** — reproduced on this repo's own corpus, where `cyp2c19_star_alleles`,
  `apoe_epsilon`, `cyp2c9_warfarin_grch37` and `hfe_compound_het` carry no `variants.csv`, name
  CYP2C19/APOE/CYP2C9/VKORC1/CYP4F2/HFE between them, and all four exited 0 having asked nothing.
  **S86's unreadable `0`, one level above the function that repaired it.** The command's guard is now
  the **roster** — nothing to check means no id-bearing table was read, and only then is no
  attestation written, which is the half of the old guard that was right; an absent `variants.csv` is
  no rows, a present-and-unparseable one still raises. **A third vacuous pass beneath them**: with
  symbols in hand and no rows, `_gene_locus_conflicts` returned `compared=0` with `None` beside it,
  the `ran(0, 0)` its own attestation docstring forbids. *(from the RM155 sweep)*

- **RM162 — `RM_TOC.md` is an index, and an index is not an allocator.** *(tooling only —
  `.claude/rm-next.py` plus its test; **no package, no schema change**, nothing a consumer installs.)*
  The `Sn` loop has allocated ids since it was built, because an id written into a document collides
  when it is stale. `RMn` had no allocator: the number was read by grepping *"the highest in use"*, and
  the window between that read and writing the entry is where a second session reads. **Reproduced by
  this repo on itself** — on 2026-09-01 two sessions sharing one working tree filed different work as
  **RM159** a minute apart, and `741ec59` renumbered one to RM161. The new tool scans every
  `docs/**/*.md` and **reserves** the next number in the same locked write; a tool that only *printed*
  the number would be the same defect with a nicer interface. **The lock is on `docs/`, never on
  `RM_TOC.md`**: a leftover lockfile would block every later run (`@flock-not-a-lockfile`), and — the
  half that was measured rather than assumed — `flock` binds an **inode**, so an atomic rename-over
  leaves the holder locking an unlinked file while a second process acquires immediately. A reservation
  is a visible `🔷` row in the index rather than a side-car it cannot see, and `--release` leaves a `✖`
  tombstone because **ids are never reused** — the first cut deleted the row, the number went invisible
  to the scan, and a released RM10 was handed straight back out. Pinned by a test that runs eight
  allocators at once **and runs the same eight with `flock` neutered to watch them collide** (5 distinct
  of 8, one number taken three times). The loop's Step 5 bullet, which told an agent to read the number
  off the index and named a highest that had been stale for 114 items, is corrected. *(the 2026-09-01
  collision)*

- **RM155 — the identifier roster read one table while eleven carry the column, and reported its
  blindness as a clean zero.** *(`just-dna-enricher`; **additive**, and **no schema change** — no
  column, no vocabulary member, no signature moves; the new report fields default to empty, so an
  existing caller reads unchanged.)* `check_identifiers` built its trait and gene rosters from
  `variants.csv` alone while **eleven** authored models declare `trait_efo_id` or `gene` — `StudyRow`
  has carried the trait column since 0.3 — so a 67-variant module carrying its trait id on all 68
  `studies.csv` rows reported nothing checked and nothing flagged, and could ship a retired CURIE with
  every gate green. **The unreadable `0` was the defect rather than the omission**: it asserted *this
  module declares no trait* and *its traits are in a table nobody read* in one breath, which is
  `@unreachable-not-absent` at a finer grain, so widening the roster alone would have left the hole —
  a wide roster still returns `[]` for a module that genuinely declares none. Both halves shipped: the
  roster is **derived from `DRAFTABLE`** (nine tables per column, asserted as an equality over the
  walked `_ALL_MODELS` rather than listed, so a kind added later joins by existing), and
  `IdentifierReport` gained `trait_tables_read`/`trait_tables_not_read` plus the gene pair, with the
  CLI count naming its own denominator. `MeasureBinRow` is correctly absent — the abstract base whose
  four concrete subclasses are each their own entry — and the three **derived** models carrying these
  columns are excluded on purpose, since a stale id in a machine-written row is the *source's*
  currency and no author can act on it. **A third instance one level up**, found by the same framing:
  `report.clean` is `all()` over a possibly-empty set, so `check-identifiers` printed a green *"all
  identifiers current"* having asked nothing at all. An absent optional table and one that exists and
  will not parse are kept apart; only the second warns. *(S86)*

- **RM154 — an rsID the source HAS was published as an absence, and the warning explaining it was
  false.** *(all three packages; **additive**, and **no schema change of any kind** — no column, no
  vocabulary member, no signature moves, and every existing module recompiles byte-identically.)*
  `enrich` writes `status: not_found` — *this source has no record of your rsID* — when the source
  answered and the **allele-aware filter rejected every locus**. Reported over five subjects of a
  64-variant longevity module authored from a GRCh37/hg19 supplementary: the paper spells the submitted
  strand, so its `G/A` meets GRCh38's `C/T`, and Ensembl returns all five immediately. Reproduced
  offline against the real path — a snapshot that has the rsID with complemented alleles and one that
  genuinely lacks it write **byte-identical rows**. This is the fourth state in the family RM98 built
  (`unreachable_rsids` = the request failed, `unconsulted_rsids` = nobody looked, `unresolved` = no
  position and silent about why): here the asking **succeeded** and the answer did not match. New
  `EnrichmentResult.allele_mismatches`, carrying `AlleleMismatch(rsid, genotype, loci, offered,
  strand_flip)`, plus one aggregated warning in both modes saying the source *has* them. **The row is
  deliberately unchanged**: a new `VALID_RESOLUTION_STATUS` member is a wire change, and *deleting* the
  row moves `resolution_signature` (`variant_key`/`rsid` are fact fields, `status` is not — measured,
  not reasoned), so what moved is the reason rather than the row. **Second defect, in the sentence the
  reporter quoted**: `hosting_verdict`'s two `False` arms shared one explanation, so a strand-flipped
  SNV was diagnosed as *"The event sizes differ, which re-anchoring cannot change"* about two 1 bp
  substitutions — `compiler.resolution.contradiction_reason` is now `undecided_reason`'s twin on the
  `False` side, with a test asserting the arms' reasons stay pairwise distinct. `strand_flip_explains`
  and `reverse_complement` land in **format** (pure string work, and the compiler's twin site needs
  them); both withhold rather than guess — a degenerate code cannot be complemented, and a palindromic
  SNV that already fits is never reported as a flip. *(S85)*

- **RM153 — the identity CIViC does not publish, recovered through a registry rather than by lifting a coordinate.**
  *(`just-dna-enricher`; **additive**, **no schema change** — one client, one snapshot derivation, three
  withhold reasons, one licence row.)* RM152's residue. CIViC publishes GRCh37 coordinates or none, and
  after every published identifier is read some variants still have no route to a GRCh38 identity. Two
  questions, answered in opposite directions.
  **Taken: the ClinGen Allele Registry.** A CAID is build-independent; the registry serves an
  rs-number *and* a GRCh38 coordinate, needs no key, and answered 102 probe requests with zero
  failures. Recovery over the direction set goes from **138/290 (48%) to 237/290 (82%)** — 52 via an
  rs-number, 12 via a coordinate, and **35 one-sided indels anchored**. The rs-number is preferred
  because ClinGen supplies it and *Ensembl* verifies it: two authorities, so the check is real, which
  is precisely what a lifted coordinate lacks. New `identity_derivation="caid"` keeps a route-bearing
  row in the snapshot instead of dropping it; `unresolvable_identity` now means no identifier at all
  and falls from 204 rows to 59. The pass runs at **draft** time — a build that fetched would forfeit
  the offline reproducibility the dated input exists to give — and `--offline` withholds those rows as
  `caid_unresolved`: **unplaced, never unplaceable**.
  **One-sided indels are anchored VCF/Picard-style.** The registry states an insertion with an empty
  `referenceAllele` and a deletion with an empty `allele`, in interbase terms; neither is a row a
  `ref`/`alts` pair can hold. Prefixing both sides with the reference base before the event is the
  left-aligned form VCF requires, and the interbase `start` *is* that anchor for both shapes, so one
  rule covers them. All 35 rows that previously read `no_identity` are one-sided indels and every one
  anchors. Verified twice: the base at `chr3:10142013` is `G`, and ClinGen's own HGVS is
  `g.10142013dup`, which is exactly the `G>GG` produced. An unreadable anchor is withheld under its
  own reason, never guessed.
  **Refused: liftover.** Reopened on request and closed on the number — ceiling 13 evidence rows on 9
  variants, honest recovery **at most one**. Three are gene-level assertions no genotype satisfies on
  any build; five are imprecise by the source's own HGVS and the registry refuses to parse them at
  all; and variant 2099 lifts *exactly* to **a different allele** than its own name and alias
  describe, which is RM48's hazard demonstrated rather than argued. `pyliftover` agrees with Ensembl
  on all 18 endpoints so buys no accuracy and downloads an unpinned chain; Picard `LiftoverVcf` was
  not run because 8 of the 9 carry no REF/ALT to feed it.
  **The registry's terms are unestablished** and recorded as such: `reg.clinicalgenome.org/site/terms`
  answers 200 with a generic broken-link page, so every axis is `None`. ClinGen's CC0 grant covers the
  gene-curation surface, not this one. Nothing is redistributed.
  Measurements in [CIVIC_SURVEY.md](probes/CIVIC_SURVEY.md) and
  [CIVIC_UNRESOLVED.md](probes/CIVIC_UNRESOLVED.md).

- **RM152 — CIViC adopted on the axis it can answer, and refused on the one it was proposed for.**
  *(`just-dna-enricher`; **additive**, and there is **no schema change of any kind** — no column, no
  table, no vocabulary member. The adoption rides on `direction` and `state`, which have existed since
  0.3, which is why it lands inside an uncut release without sizing it.)* S84 proposed CIViC as a
  second `clin_sig` concordance authority; measured, its germline subset carries five ACMG-tier calls
  and **zero benign-class**, so `discordant` is unsayable and the check would read `single` or
  `concordant` by construction. The same measurement found 1,458 germline rows on
  `Predisposition`/`Protectiveness` — the **`direction`** axis — where the `NA` count is 0. So the
  drafter that was rejected for "rows with an empty significance column" is right on `direction` and
  wrong only on `clin_sig` (812 `NA`), and that is what shipped.
  **New `civic build`**: a dated release (`--release 01-Aug-2026`) reduced to one parquet plus
  `release.json`, byte-reproducible. It reads the **bulk TSVs, not the GraphQL API**, because only the
  download side is dated — and that surfaces a fact neither surface declares: the TSV is
  `accepted`-only at 4,903 rows while the API defaults to `NON_REJECTED` at 11,518, so **a count from
  one is not comparable with a count from the other**. Three inputs are required, because
  `MolecularProfileSummaries.tsv` is what tells a combination genotype from a dangling reference.
  **New `draft-panel --source civic`**, writing `direction` and never `clin_sig`; `--clin-sig` is
  reported inert rather than silently ignored. **New `CIVIC_TERMS`** (CC0 1.0), distinctive not for
  permitting redistribution — five sources here do — but for asking nothing back.
  **A `direction`-axis concordance record was refused**, which was RM152's open question: genuine
  risk-versus-protective opposition is **0** at every scope and status basis, the three contested
  variants are claim-against-refutation and dissolve under `ACCEPTED`, and **nothing else in the
  enricher fills `direction`**, so there is no second authority to be concordant with.
  **Coordinates are GRCh37 or absent, never GRCh38**, and the snapshot survives that by reading the
  rsID and GRCh38 accession CIViC publishes beside them rather than lifting anything — RM48's rule
  applied, and better than it hoped, since a published rs-number is an independent value resolution
  can cross-examine. The residue is RM153. **A refutation is kept with its direction withheld**:
  "does not support predisposition" removes a claim without establishing its opposite.
  **One fix in shared code, found by dogfooding rather than review** — `append_partial_rows` built its
  covered-set from `partials[0].match_on` while comparing each row against its own, so a mixed-arity
  batch re-added rows on **every lap**: invisible on a first run, a file that grows thereafter.
  Providers now pass one constant tuple and a mixed batch is refused.
  Measurements in [CIVIC_SURVEY.md](probes/CIVIC_SURVEY.md); the decision is the RM152 addendum in
  [PROPOSAL_0_7](proposals/PROPOSAL_0_7.md).

- **RM146 — every authored column now says which release it appeared in.**
  *(`just-dna-format`; **additive** — a marker on each field declaration. No column, no parquet, no
  signature, no manifest field.)* A module authored on 0.6.6 met a registry running 0.6.1 and got
  `studies.csv line 2 [curator]: Extra inputs are not permitted` — byte-identical to what a typo
  (`[curatr]`) produces, and the two want opposite actions from an author: upgrade the reader, or fix
  the cell. pydantic's message under `extra="forbid"` could not carry the distinction, because the
  information was not in the model.

  **New: `just_dna_format.base.since("0.6.5")` on every authored field, read with
  `base.field_first_seen(model)`** — a plain `{field: release}` map, so any tool rendering our findings
  can answer *when did this column appear* offline. It composes with `vocabulary()` in one
  `json_schema_extra` dict rather than replacing it. `stamped_identity_field` now takes `first_seen`
  as a **required** argument: a compiler-stamped column is still one an older reader refuses.

  **The backfill was measured, not recalled** — parsed per release tag from the AST rather than
  imported, since old code need not import under a current Python. 414 fields across 31 models: 115
  date to 0.2.0, 81 to 0.4.0, 150 to 0.5.0, 160 to 0.6.0, 3 to 0.6.5, and 78 land in 0.7.0. The answer
  is per **(model, field)**, never per name: `curator` is on `VariantRow` from 0.2.0 and gains its
  `StudyRow` twin only in 0.6.5.

- **RM117 — an answered conflict the archive has since resolved says so, instead of reading as a typo.**
  *(`just-dna-format` + `just-dna-compiler`; **one new warning code**, no field and no signature moves.)*
  `clin_sig_concordance.csv` holds contested subjects only and is rewritten whole, so a subject leaving
  the record means the authorities stopped disagreeing — which is how an author learns the archive
  caught up with them. An `overrides.csv` row answering that conflict then reaches nothing, and until
  now it drew the generic *the subject may be mistyped, or the correction may be aimed at a row the
  compiler drops*, put to an author whose judgement had just been confirmed.

  **New: `overlay_answer_vindicated`** (actionable — the author can retire the overlay row, and nobody
  else can). It is an observation about the record and not a verdict: the authorities now agree and the
  row is unnecessary; who was right about the biology is not something a compiler can say. Scoped to
  that one table, because every other unmatched update is ambiguous and takes RM137's split.

  This is RM117's observability half. The **severity** half stays closed, and the second signal — a
  justification written about a value the source has since changed — is **RM151**, below: it needs the
  archive's value now against its value at record time, so it needed a fetch and an enricher home.

- **RM151 — an answer written about a disagreement the archive has since changed says so.**
  *(`just-dna-enricher`; **two new warning stems**, no field, no schema and no signature moves.)*
  An `overrides.csv` row against `clin_sig_concordance.csv` is a judgement about a *particular*
  disagreement, and its `reason` explains why. When the archive later says something else, that reason
  describes a disagreement that is no longer the one on record — and nothing said so.

  `enrich()` now compares each authority's fresh call against **the previous run's
  `clin_sig_authority_calls.csv`**, per `(variant_key, genotype, authority)`, for every subject the
  module's overlay answers. That table is the only place this format keeps what a source said at the
  time, so the finding **names it**: an overlay row against `frequencies.csv` or `resolution.csv` has
  no recorded baseline and nothing here promises one. Warns in both modes, escalates in neither.

  Three states, and withheld is never *unchanged*: `no_prior_record` (first run, unreadable previous
  record, or the authority was unchecked when the answer was written) and `unchecked_now` are info
  notes, not agreement. A difference that is only our own normalizer moving — same verbatim
  `clin_sig_raw`, different normalized member — is reported as a separate sentence, because folding it
  in would accuse a source of a change we made.

  **A move is observable exactly once**, by the run that notices, because the commit rewrites the
  baseline it read. That is the honest shape for an observation; persisting it needs the overlay row
  bound to the value it justifies, which is an authored-surface change and the binding RM117's
  objections all turned on missing. Silent on a module with no overlay answers, which is every module
  today. New surfaces: `clinical.answered_call_shift`, `concordance.shifted_authority_calls` /
  `read_recorded_calls` / `answered_call_sentences` / `answered_call_notes`,
  `licensing.overlay_answered_subjects`, and `EnrichmentResult.answered_calls`.

- **RM138 — closed with its numbers measured; no code changed.** *(documentation only.)* `carried`
  duplicates the text of the warnings it names, growing `compilation` **1.84×** across the reference
  corpus. Re-measured with the compression a real transport uses: **1.06× gzipped** over the corpus and
  **1.13×** on `pathogenic_clinvar`, the 113-warning module the item was filed about — because
  `carried` is a verbatim subset of `warnings`, which is precisely what DEFLATE's back-references
  eliminate. The whole with-`carried` payload gzips to 0.21× the *uncompressed* warnings-only one.

  **The encoding stands, and the recommendation is to serve manifests compressed** where the size lands
  — a catalog, an API response, anything shipping `manifest.json` over a wire. The three cheaper
  encodings stay rejected for the reasons the item already recorded. Closed inside 0.7 deliberately: a
  fourth encoding after 1.0 would be a removal, and removals are major-only.

- **RM136 — the enricher reads the author's overlay, so a correction stops coming back forever.**
  *(`just-dna-compiler` + `just-dna-enricher`; **additive** — one loader made public, one new counter
  on an internal result, no manifest field and no signature moves.)* The compiler applies
  `overrides.csv` before any check reads a row; the enricher re-read the raw derived file, so an
  author who corrected a `resolution.csv` cell through the overlay kept being told the same finding on
  every run, with nothing saying the correction had been recorded and honoured one tier over.

  **Read-only, at input reads, per field.** The enricher never writes through the overlay. Passes that
  read `resolution.csv` as an *input* (`frequencies`, `assertions`, `identifiers`' gene-locus check)
  now see the post-overlay rows; every **merge baseline stays raw**, because a pass that reads its own
  output file writes it back and post-overlay rows would bake the correction into the derived table. A
  finding is answered only when the overlay updates the very cell it is about.

  **Answered is not agreed**: the pair stays in the denominator and `PairCheck.answered` counts it,
  with one INFO line saying the correction is recorded. Dropping it would report a cleaner module than
  there is. New public API: `just_dna_compiler.compiler.load_overlay`, plus
  `licensing.overlaid_input_rows` / `licensing.overlay_answers` in the enricher — there is deliberately
  no second implementation of `apply_overrides`.

- **RM137 — the unmatched-overlay warning is now a property of the module, not of the lap.**
  *(`just-dna-format` + `just-dna-compiler`; **one warning code added, one reworded** — no field, no
  parquet, no signature moves.)* An overlay `update` naming a row the compiler drops matched on lap 1
  and warned on lap 2, so a module and its own `compile → reverse → compile` disagreed on
  `manifest.compilation.warnings`. The stable quantity turned out to be a property of the **target** —
  *could an artifact of this module carry that row at all* — which is computable from data that
  survives the round trip, so it answers the same on both laps whether or not the row is there to
  match. The unreachable finding therefore fires **matched or not**; that asymmetry is the fix.

  **Two codes where there was one**, and neither reading is "a typo" — a mistyped PMID is also an
  uncited one, so a mistake lands in the unreachable bucket:
  - `overlay_update_target_unreachable` (**new**, actionable) — no artifact of this module can carry
    the row: mistyped subject, or a correction aimed at a row the compiler drops, which is fine.
  - `overlay_update_unmatched` (**reworded**, so grep it afresh) — the subject *is* cited or
    positioned, so the table is short rather than the correction wrong. Re-run the enricher.

  **Scoped to `literature.csv` and `resolution.csv`** (`LOSSY_OVERLAY_TABLES`), the only two a reverse
  rebuilds from something narrower. The other six rebuild whole, so their warning was lap-stable
  already and its text is unchanged. `apply_overrides` gains an additive `defer_unmatched` keyword;
  `update_targets` / `classify_update_targets` are the split, and `cited_pmids` /
  `literature_target_survives` / `resolution_target_survives` are the predicates.

- **RM150 — `direction` gains `contested`; `unknown` stops meaning two things.**
  *(`just-dna-format`; **additive** — a new member on an existing vocabulary. Nothing re-points, so no
  published module changes meaning and nothing drifts.)* `unknown` had been carrying both *nobody
  assessed the sign* and *the sources disagree about it* — an absence and a finding — and RM148's own
  field description said so without giving a consumer any way to tell them apart. **`unknown` keeps
  its original meaning**, because re-pointing a shipped member would silently change what every
  published module already says by it; `contested` is added beside it, using the word this workspace
  already uses one table over (`clin_sig_concordance.csv`).

  This is the shade RM148 could not fold into a pair. An unestablished sign is still a sign, so
  *evidence that does not exclude either direction* is `direction=<sign>` +
  `stat_significance=not_significant` and needs no member — but no pairing of the two axes says *two
  sources disagree about the sign*.

  **Upgrading a legacy module is unchanged.** `_STATE_TO_DIRECTION` deliberately gains nothing: no
  legacy `state` value means *contested*, so only an author writing `direction` directly can produce
  it. `stat_significance` gains nothing either — a disputed sign is not a disputed strength.
  `contested` projects to `state=neutral` through `trimmed_state()`, like `unknown`, and that entry is
  **explicit**: the map is read with a default, so a member missing from it projects silently rather
  than failing, and the guard is now an equality over the walked vocabulary.

- **RM108 — a re-curation is recognised, and currency is derived rather than marked.**
  *(all three packages; **additive** — one new manifest field and two new warning codes. No column
  changed, so `gene_validity.signature` does not move and no module recompiles to new bytes.)*
  ClinGen's `assertion_id` embeds the curation timestamp, so a re-curated assertion arrives under a
  different id, misses the merge key, and is appended beside the row it replaces —
  `manifest.gene_validity.classifications` then published `["definitive", "refuted"]` with nothing
  saying which stood. **The newest `classification_date` is now read as current and nothing is
  deleted**; both rows stay in the file so the drift is visible.

  **The marker column the item was filed for does not exist, deliberately.** The row that must be
  marked is the one *already in the file*, and merge-not-clobber forbids the pass editing it — so a
  stored marker would be correct on every run except the one that created the ambiguity. Currency is
  derived at every read (`just_dna_format.gene_validity.classify_currency`, public), grouped on
  `(gene, disease_id, moi, submitter)` — the source's grain minus `dataset`.

  **Two edges withhold rather than guess:** a tie on `classification_date`, or any member of the group
  stating none, leaves no row current and none superseded; those groups publish all of their
  classifications. New: **`manifest.gene_validity.superseded_count`**, and the warning codes
  `gene_validity_superseded` / `gene_validity_currency_undecidable`, both **carried** — an author's
  only available edit is deleting a row, which falsifies the record. They warn in both modes in both
  tiers and escalate in neither; `validate` reports what `compile` reports.

  **One behaviour change beyond gene-validity:** the compiler's fact-table loop now de-duplicates
  check warnings on the message, as every both-sides check already did. This is the first fact check
  the pre-flight also runs, and without it the line — and its `warnings_summary` count — arrived twice.

- **RM103 — the manifest now records the version that was read, not only the one that was invented.**
  *(`just-dna-format` + `just-dna-compiler`; **additive** — a new optional manifest field, no digest
  moves.)* `normalize_version` strips every non-digit and pads to three zeros, so `version: abc`
  becomes `"0.0.0"` — deliberate since RM17, and unchanged here. What changes is that the artifact
  recorded only the *result*: `manifest.identity.version` read `0.0.0` with nothing beside it saying
  the author wrote `abc`. **New: `manifest.identity.version_coerced_from`**, the authored string when
  the model rewrote it and `None` when it was already canonical SemVer. The compiler's warning naming
  both values is unchanged and still fires in `compile` and `validate` alike; a build log is just not
  what a consumer holds.

  **`reverse_module` now re-emits the pre-coercion string**, recovered from the artifact's own
  `manifest.json` (`version_coerced_from` first, `version` second). Re-emitting the coerced one would
  leave the next compile nothing to coerce, so the new field would go absent on lap 2 and a module
  would disagree with its own round trip on a published field. An explicit `--version` still wins, and
  a bare parquet directory with no manifest still leaves the key out. **Side effect worth knowing:**
  reverse previously dropped `module.version` entirely unless a caller supplied one, so a reversed
  spec now carries the authored version where it used to carry none. Nothing hashes on it.

  The **refusal** half of RM103 — should a digitless version be rejected outright — is unchanged and
  stays on the 1.0 cleanup tracker; it is a tightening, and no sentinel SemVer exists to coerce to.

- **RM110 — `constraint_flags` had two producers, two encodings, and one of them inside the fact set.**
  *(`just-dna-format` + `just-dna-enricher`; **one existing artifact's digest moves** — see the cost
  line.)* The live gnomAD route pipe-joined its flag list; the bulk-TSV snapshot route copied gnomAD's
  **JSON array literal** into the cell. Re-probed against the published v4.1 parquet before any code
  moved: of 18,111 rows **none** is null or empty — 17,403 carry `[]` and 708 carry a real literal in
  14 distinct shapes — so `if row.constraint_flags:` was true for **100%** of snapshot rows where the
  flagged fraction is 3.9%, and splitting a two-flag cell on `|` returned one bogus token. The column
  is inside `GENE_METRICS_FACT_FIELDS`, so the same gene fetched two ways minted two
  `gene_metrics.signature` values.

  **Fixed on the model, not in the fetching tier**: `just_dna_format.gene_metrics.normalize_constraint_flags`,
  bound as a `mode="before"` field validator (neither producer hands over the declared `str | None`,
  and a `mode="after"` validator cannot rescue a value the type rejects first). The published snapshot
  is immutable and every `gene_metrics.csv` already written from it carries `[]` on disk, so a
  producer-side fix would have left those tables contradicting the column's own description. Three
  call sites share the one function — the live route, `lookup_snapshot` (the published snapshot) and
  `constraint_build` (future ones) — and it is idempotent, so a rebuilt snapshot passes unchanged.
  "Empty → null" was only half the fix: the non-empty cells needed parsing, or the 708 flagged rows
  stayed unreadable. A bracketed string that does not parse is kept verbatim rather than guessed at.

  **Cost, measured:** exactly one row in the reference corpus — `reference_examples/hboc_palb2/`
  carried `constraint_flags=[]`, so its `gene_metrics.signature` and `artifact.digest` move; the
  checked-in CSV was corrected in the same commit. Nothing else in the sixteen examples changes.
  **If you have compiled modules from the v4.1 constraint snapshot, their `gene_metrics.signature`
  will move on the next recompile, and that is the fix arriving rather than a regression.** The field
  description, false on the snapshot leg in both directions, was rewritten.

- **RM147 — a source read by hand that yields no row had nowhere to go, and the home already existed.**
  *(`just-dna-format`; documentation and a test — no behaviour changed.)* Filed and answered on
  2026-08-31 from a consumer report (S82), which asked for a view rather than proposing a shape.

  An agent read five literature services by hand to confirm the papers behind two rows and recorded it
  as five `licensing.csv` rows at `layer=literature`. The reporter removed them on our own two rules —
  a literature source's terms are per **article** (RM46), and a pass that put no row in a table records
  no source (RM142) — and measured that they bought no enforcement. Then asked the real question: after
  removal, nothing anywhere records that a human went and looked.

  **The home already exists.** A `literature.csv` row no study, bin or pharm row cites is kept in the
  CSV and dropped from the artifact with `literature_row_uncited`, shipped in RM79 for a citation the
  author deleted — and it is the same shape for the opposite case, a paper read that did not become a
  row. It is structured and checked, it **cannot make a licence claim**, and it is about the *paper*,
  which is the thing consulted; a service is only how the author reached it.

  **Consumers:** nothing changed. `LiteratureRow`'s docstring now says this is that case's home and why
  the licensing table is not, and a test authors the reported shape — two articles, one cited and one
  not, green `--strict`, the uncited one named, and no `licensing.csv` at all, because nothing is owed
  for reading an abstract.

- **RM148 — `direction` and `stat_significance` are one pair, and the description did not say so.**
  *(`just-dna-format`.)* Filed and built on 2026-08-31 from a consumer report (S83), an hour after S80
  was accepted and in the same spirit.

  Two runs of a byte-identical prompt, same model and paper, wrote different values for one variant on
  one body of evidence: `risk`/`suggestive` against `unknown`/`not_significant`, both green. The
  evidence was two cohorts trending the same way at p ≈ 0.073, combined OR 3.58 with a CI of 0.96–13.4
  at 28.4% power — and both readings were defensible against a description that named the four members
  and said only *orthogonal to `state`*.

  **Not a vocabulary gap.** `direction` records the sign of the reported estimate; `stat_significance`
  records how far to lean on it; and the orthogonality is itself the answer to *is a sign you cannot
  lean on still a sign* — yes, because the other column says you cannot lean on it. The state the
  report wanted a member for is already the **pair**, `direction=risk` + `stat_significance=
  not_significant`, which authors and validates today.

  The description now carries that reading and bounds `unknown`: *no sign to record* — not assessed, or
  the sources conflict — **never a sign you may not act on**. Writing `unknown` for a weak trend
  discards the sign the paper reports and leaves `stat_significance` speaking about nothing.

  **Consumers:** one description string, so anything rendering `model_fields` picks it up. No member
  added — a *looked, no sign established* member would be a second spelling of the pair, which is
  Principle 5's overloading arriving as a synonym, and permanent under P3. A test asserts the two
  vocabularies stay disjoint but for `unknown`.

- **RM144 — the licence-disagreement warning printed the remainder as though it were the whole set.**
  *(`just-dna-compiler`.)* Filed and built on 2026-08-31 from a consumer report (S79).

  The check filtered the annotation-layer rows to those whose licence *differs* from the declaration,
  then rendered that remainder as the whole set. A two-source module declaring `CC-BY-NC-ND-4.0` — an
  exact match for one row, and the binding constraint on the artifact — printed *sources report
  ['CC-BY-4.0']*, with the agreeing row invisible in the sentence complaining about agreement.

  **Two problems with different repairs read identically:** *your declaration is unsupported* versus
  *your declaration is not universal*, the second being the ordinary mixed-licence shape where the most
  restrictive term binds and the declaration is already correct. It cost two agents a full
  re-adjudication that found nothing wrong, and it survived RM142's fix — removing the phantom row
  leaves a real disagreement still rendered as total.

  The count now leads and the agreeing rows are named beside the disagreeing ones, with a distinct
  sentence for the genuinely-unsupported case. **The denominator counts rows, not distinct licences** —
  two sources sharing a licence are two obligations — and a licence-less row or a non-`annotation` layer
  stays outside it. Suppressing the warning when any row matches was refused, on the reporter's own
  argument: a module declaring the least restrictive of several is exactly the one worth warning about.

  **Consumers:** the message text changes; `declares license` still leads it, which is the fragment the
  existing test keys on, and the non-escalation is unchanged and re-pinned. No reference example moves a
  digest, signature or warning — the corpus has no mixed-licence module, which is why this survived it.

- **RM145 — `state`'s six members were printed as peers, and two of them are retired in our own code.**
  *(`just-dna-format`.)* Filed and built on 2026-08-31 from a consumer report (S80).

  `VariantRow.state` was described as `One of: risk, protective, neutral, significant, alt, ref` — six
  values, no standing — while `derive.py` calls `alt`/`ref` **the retired descriptors** and maps both to
  `direction=unknown`. A consumer whose authoring surface passes our descriptions through verbatim
  (deliberately, so a vocabulary change reaches an author without being restated) therefore offered an
  agent six equal choices, and it picked `alt` for a heterozygote. **The reporter had to read
  `derive.py` inside their own `.venv` to author one cell honestly.** Measured across the sixteen
  reference examples: 377 `risk`, 4 `neutral`, and zero uses of `significant`, `alt` or `ref`.

  The description now separates current members from superseded ones and names each group's successor.
  **Three groups rather than the two the report asked for:** `state` is the Principle 5 anti-pattern the
  charter names by hand, so the split is by which axis a value was really on — `significant` is a
  significance claim that `stat_significance` owns, not a dead value, and grouping it with `alt`/`ref`
  would tell an author it means nothing when it means something this column is the wrong place for.

  **Consumers:** one description string, so anything rendering `model_fields` — `describe`,
  `requirements`, `reference` and the reporter's own surface — picks it up with no change of their own.
  No vocabulary member added or removed and nothing invalidated; removal stays major-only and was not
  requested.

- **RM143 — the enricher diagnosed a wrong-assembly coordinate and `compile --strict` built over it
  anyway.** *(`just-dna-compiler`.)* Filed and built on 2026-08-31 from a consumer report (S78).

  A GRCh37 coordinate pasted into a GRCh38 module — `rs61849494`, 5.6 Mb and a strand flip away from
  where the module says it is. `enrich --strict` refuses with a diagnosis naming the rs-number to author
  instead; `enrich` best-effort reports it and writes the table; and `compile --strict` then succeeded
  **silently**, over a module internally consistent and about the wrong locus.

  **Two of the reporter's three asks were already shipped**, which is half the answer. Their option (2),
  re-running the rsid↔coordinate check in the compiler, is refutable on the data: `resolution.csv` holds
  one coordinate, not both — for a coordinate-authored row the enricher records what the author wrote —
  so there is nothing to compare without a fetch, and P2 forbids the fetch. Their option (3), a compile
  warning, is `verification_findings_recorded`, which shipped in this same release and is absent from
  the 0.6.6 they measured.

  What was missing was the last step of their option (1): the diagnosis reached `verification.json` and
  **no severity attached to it**. `build_disagreement_error` now refuses a `strict` compile on a recorded
  `genome_build_agreement` finding, in both `validate_spec` and `compile_module`, with the error equal on
  both sides and placed ahead of `output_dir.mkdir()` so a refusal writes nothing.

  **The strict line does not move.** `strict` still means reproducible, never right — the compiler has no
  reference and a file shifted by one base still passes. This one check is the exception on
  *internal-consistency* grounds: its findings say the rows are on a different assembly than the
  `genome_build` the module declares, which is one authored file contradicting another rather than the
  module disagreeing with an outside archive. Every other recorded finding still only warns, pinned over
  four checks including `reference_allele`, which produces this diagnosis's own input.

  **Consumers:** a `strict` compile refuses a spec whose `verification.json` records a wrong-build
  finding — new behaviour for anyone compiling one, and the point. Everything else is unchanged: no
  attestation is silent (an unverified module is the ordinary case), `findings=0` is a clean bill, and a
  `skipped` record is unknown, which is what `--offline` writes. `best_effort` builds and warns as
  before. No reference example carries such a finding, so the 0.7.0 release record is unaffected.

- **RM142 — the dosage pass declared a ClinGen obligation for a module ClinGen curates nothing of.**
  *(`just-dna-enricher`.)* Filed and built on 2026-08-31 from a consumer report (S77).

  A single-variant `SIRT6` module. The pass reported `dosage: missing: [SIRT6]`, wrote no
  `gene_metrics.csv` row, and wrote a ClinGen row into `licensing.csv` anyway. That table travels to
  the registry and is read as *this module uses this source*, so the module carried a false statement —
  and it fired `declared_license_disagrees` against a declared licence that never met ClinGen's, sending
  an author to adjudicate a conflict that does not exist. Both reproduced.

  **The compiler cannot catch it.** `_source_checks` exempts the `annotation` layer from its orphan
  warning by design (RM46), because that is where an author is told to record a hand-read source and
  warning about it would make compliance noisy while omission stayed silent. Only the pass knows whether
  it contributed.

  The fix is the rule the rest of the family already follows: `gene_metrics`, `frequencies`,
  `assertions` and `gene_validity` all derive the source set from the rows they wrote, so a pass that
  wrote nothing records nothing. `clingen.py` alone built a fixed row and wrote it unconditionally.
  **The siblings were checked rather than assumed** — run offline over a module they cover nothing of,
  neither writes a licensing file at all.

  **Consumers:** a module whose dosage pass covered no gene no longer carries a `clingen` row, and no
  longer warns about a licence disagreement it had no part in. A module ClinGen actually fed is
  unchanged — keyed on what this run covered, not on what the table holds and not on the absence of
  missing genes, with tests for all three. No reference example changes, so the 0.7.0 release record is
  unaffected.

- **RM141 — `validate --strict` blessed a module `compile --strict` refused, whenever the resolution
  table was partial.** *(`just-dna-compiler`.)* Filed and built on 2026-08-31 from a consumer report
  (S76) whose headline mechanism did not reproduce, and whose second finding was ours.

  The report: an `enrich` killed by a quota limit left a `resolution.csv` covering 201 of 263 subjects,
  and — the urgent half — merge-not-clobber was said to turn that into a silent wrong answer, since
  re-running would merge onto the stale rows and never retry the missing 62. **That does not
  reproduce, on this tree or on the `v0.6.6` they ran.** `enrich` gap-fills: a run over a table
  covering one of three subjects asks the source about exactly the other two. The atomic write they
  asked for is also already shipped, as RM128 in this same release, which is why the interrupted run
  left the previous table rather than a truncated one.

  **The reporter then corrected their own account**, which sharpens what this closes: the file was
  never truncated — 203 sorted rows, a clean final newline, and the 62 absent rsIDs scattered across the
  whole range rather than forming a tail. A complete write of an incomplete resolution *set*, which
  matches the code: a subject whose live request could not be made is written as no row at all, so the
  table never states a negative nobody established. Nothing was interrupted, so the atomic writer would
  not have prevented it — and the same file comes out of a `best_effort` run that completes normally
  over an unreachable source. The closure is this item, by the right route: reading the table against
  the spec beside it is indifferent to *why* a row is absent.

  **What is real is that nothing said so until the compile.** `compile --strict` refuses a module whose
  variants have no position after resolution; `validate --strict` did not report it at all. So the
  pre-flight passed clean and the compile immediately after refused — the third break of the parity
  rule, hiding behind that rule's own exemption. What stays compile-only is a check reading *resolved*
  rows, and whether the injected table **can** place a row is arithmetic over bytes the pre-flight has
  already loaded.

  `resolution.unresolved_subjects` is the predicate resolution applies, now called from both sides
  rather than restated, and under `strict` the pre-flight appends the compile's error verbatim. Two of
  the compile's own distinctions are kept: nobody-asked is not asked-and-absent, and `--no-resolve`
  silences the check the way it silences the fill. A **double-report** was found doing it — both passes
  reach the finding for one subject, measured at 24 warnings for 12 subjects with `warnings_summary`
  counting 24 — and is de-duplicated on the message.

  **Consumers:** no schema change, no new field, no new warning code. A spec that was going to be
  refused by `compile --strict` is now refused by `validate --strict` too, with the identical message —
  which is a behaviour change for anyone treating a green `validate` as a compile guarantee, and is the
  point. Measured: no reference example moves its `artifact.digest`, `content_signature` or warnings,
  so the 0.7.0 release record is unaffected; none of the sixteen has a partial table, which is why this
  survived a corpus that size.

- **RM140 — a study row's p-value and effect size were asserted to belong together, and nothing
  recorded what either came from.** *(`just-dna-format` + `just-dna-compiler`.)* Filed and built on
  2026-08-31 from a consumer's reproducibility benchmark (S75), after the proposal round had closed —
  it is not one of the twelve and lands inside this same uncut number, because a new optional column is
  what sizes a release.

  Two agents, byte-identical prompts, the same three DOIs, overlapping on exactly one row: `p_value`
  0.36 against 0.75, `effect_size` 1.42 on both. Neither was a misreading. The paper reports two
  analyses of the same association — an allelic Fisher's exact test (`OR 1.4, p 0.36`) and a univariate
  logistic regression (`OR 1.42, p 0.75`) — and one run's row carried the second's magnitude beside the
  first's p-value. **Everything was green**, `strict` on both `validate` and `compile`, `audit_module`
  and `quotes_found` included: the provenance quote is verbatim and correct because it grounds the
  significance *verdict* and contains no statistic at all, so quote verification is structurally blind
  to this. `study_design` describes the **study**; nothing described the **analysis**, so a correct row
  and a mispaired one were byte-indistinguishable to every consumer and every check — and no check could
  be written, because the facts it would compare were recorded nowhere.

  **`StudyRow.statistical_test`** is one optional free-form column shaped like `study_design`: which
  test or model produced this row's numbers, and what it was adjusted for. No vocabulary, and
  **deliberately no gate** — the reporter argued that against their own ask and is right, since the
  gate is unwritable before the column exists and shipping both would make every published row
  retroactively incomplete.

  **The one behaviour change is the duplicate-citation warning.** `duplicate_study_citation` reads a
  repeated `(variant_key, pmid)` as *the same claim written twice*, which two rows naming two analyses
  are not; **both stated and different** now suppresses it, and nothing else does. An absent
  `statistical_test` is *unknown*, and unknown against a stated value cannot establish that two rows
  describe separate work — Kleene rather than `a != b`, which would suppress on every absent cell and
  silently retire the check for every module written before the column existed.

  **Measured, not asserted.** `artifact.digest` moved on **10 of the 16** reference examples — exactly
  the ten carrying a `studies.parquet` — and `content_signature` on **none** of the sixteen. The
  published `0.7.0` release record was re-measured with it rather than left standing: its two parquet
  axes read `4/15` before this item and read `14/15` after, the `studies.parquet` column is declared,
  and the concordance-parquet declaration that called itself *the release's most visible consequence*
  was corrected, because it was a measured claim and stopped being true. The gate exits 0 against the
  amended record.

  **Consumers:** one optional column on `studies.csv` and `studies.parquet`, read by nothing that does
  not want it; unset, it is omitted from `content_signature`, so no published module's identity moves.
  The warning's code and message are byte-identical for every case that still reports. `_KEY_FIELDS` is
  **not** widened — the published `key.columns` for `studies.csv` is still `(variant_key, pmid)`, and
  re-keying a shipped authored table is major-only. Note the premise this corrects: two rows sharing a
  variant and a PMID have always both reached `studies.parquet` — the duplicate is a warning, never a
  drop — so the capability was there and only the legibility was missing.

- **The 0.7 round's files were closed out.** *(Documentation only — no package changed.)* Four entries
  sat in forward-only files with a `SHIPPED` banner on them, which reads as late rather than done:
  RM126 and RM71 in `ROADMAP_0_7.md`, RM133 and RM134 in ROADMAP.md. All four moved to
  [ROADMAP_HISTORY.md](ROADMAP_HISTORY.md), so the round's twelve are now in one place.

  **`ROADMAP_0_7.md` closed with them, and the succession is the point rather than the tidying.** The
  minor-deferral file is named for the release that will decide its contents, so a cut closes one and
  opens the next: the round is in [history/ROADMAP_0_7.md](history/ROADMAP_0_7.md) with the seven
  entries that shipped or closed, and the ten still waiting — RM122, RM23, RM16, RM28, RM56, RM65,
  RM66, RM67, RM68, RM84 — became [ROADMAP_0_8.md](history/ROADMAP_0_8.md), unchanged but for the file they sit
  in. `PROPOSAL_0_7.md` stays beside the other five concluded threads in `docs/proposals/` and is
  marked a record rather than a plan; it no longer wins over anything, because everything it decided
  has landed.

  Every inbound link was retargeted **by item rather than by path** — a link to a deferral that moved
  now resolves in `ROADMAP_0_8.md`, one to an entry that shipped resolves in `ROADMAP_HISTORY.md`, and
  one to the round itself resolves in `history/`. Verified by `test_doc_links.py`, which is the
  authority here rather than a fresh sweep: it exempts a consumer's byte-frozen prose, and **three
  links in an archived report were reverted after being retargeted** — including the `ROADMAP.md#rm89`
  in S35 that the exemption test asserts on, which records where RM89 lived on the day it was written
  and whose current pointer is in the reply above it. Our own replies in that file *are* ours to
  correct and were. Three stale counters in ROADMAP.md were fixed in passing, including the *Active
  items* enumeration, blind for the third time — it read *not one of them is a decision* through the
  three decisions filed beneath it.

- **RM139 — the release gate could not tell a broken compile from a spec that outgrew the old
  compiler.** *(`just-dna-format` + `just-dna-compiler`.)* Filed by running RM126's own gate for real
  at this cut, where it refused the release over `reference_examples/cyp2c9_warfarin_grch37/`: RM70
  put the optional `requires_callable` column on `pharm_variants.csv`, that example uses it, and 0.6.6
  refuses the spec under `extra="forbid"`. Nothing had failed — the previous release cannot produce a
  before state for it, so no like-for-like comparison exists — and this recurs in **every minor that
  adds an authored column and exercises it in the corpus**, as it does for any example newer than the
  last release. The gate read *one side only* as *a compile failed* and the tag had to be waved
  through by hand.

  **The two directions are facts about different releases, and the gate now says which.** A module in
  the BEFORE tree and not the AFTER one is a regression **in the release being cut**: still fatal,
  unconditionally, and now carrying the compiler's own errors, which `build_outputs` had been logging
  and throwing away. A module in the AFTER tree and not the BEFORE one fails until the published
  record's new `ReleaseRecord.unmeasured` list names it. `SweepMeasurement` splits `unmeasured` into
  `only_before`/`only_after` and keeps the union as a derived property; the sweep's JSON keeps its
  original `unmeasured` key and adds the two halves beside it, so a release script piping to `jq` is
  unaffected. `UNMEASURED_MODULE_PHRASE` still appears in both messages for the same reason.

  **`unmeasured` is a denominator, not the per-module escape hatch the roadmap entry refused**, and
  the difference is that the gate checks an **equality** against what it could not measure rather than
  a membership test: a module measured on both sides cannot be excused by listing it (that is reported
  as a note), a regression cannot be excused by listing it, `as_record` refuses to mint a record over
  one, and a movement on a measured module gates however the list reads. `as_record` fills the field
  from the measurement, so the exclusion is forced into the record the same way `declared` is —
  extending the existing mechanism, not adding a second kind of gate input. Records written before the
  field read `[]`, which is their correct claim; the 0.7.0 record is backfilled with the module its own
  `evidence` sentence already named.

  **Consumers:** `ReleaseRecord` gains one optional list field, minor-legal under Principle 3 and read
  by nothing that does not want it. `build_outputs` now returns `(outputs, failures)` — a compiler
  internal, but a release script calling it directly must unpack.

  Re-measured end to end rather than asserted: the 0.6.6 → 0.7.0 sweep was re-run over all sixteen
  reference examples with 0.6.6 installed in an isolated environment — fifteen measured, one refused on
  `requires_callable]: Extra inputs are not permitted`, gate exit 0 against the shipped record where
  the cut had needed a human to read past it, and exit 1 naming the module when one is removed from the
  spec root instead.

- **RM134 § B — the concordance check takes a second authority, and the record has a producer.**
  *(`just-dna-enricher`, plus one optional `module_spec.yaml` field in `just-dna-format` and its
  one-line passthrough in `just-dna-compiler`.)* PubMind (RM134 § A shipped its snapshot) joins ClinVar
  as an annotation authority, and `clinical.clin_sig_concordance` becomes an N-authority check whose
  seam is RM130's `classify_concordance` — a pure function that already knew nothing about ClinVar.
  `pubmind.py` is the runtime reader over the snapshot, duckdb beside the polars builder; there is
  deliberately no `lookup_loci` on it, because PubMind's coordinates are back-mappings of extracted
  text and nothing it produces may enter `resolution.csv`.

  **The three-way check subsumes the two-way rather than running beside it.** With no PubMind snapshot
  that authority's call reads `unchecked` on every subject, and the degenerate case is exactly the
  ClinVar-only finding: the same subjects are contested, the same conflicts are logged in the same
  pinned words, and no author meets one disagreement twice. What changes is what the record withholds
  — `authority_concordance` reads `unchecked` rather than `single`, because one authority speaking
  while another was never asked is not corroboration and must not be recorded as any.

  **The record now has a caller.** RM130 shipped the models, the classifier and the writer with
  nothing producing them; `enrich()` builds the record from the comparison it already ran — never a
  second pass over the snapshot — and commits both tables at the gate, after every strict refusal, so
  a refused run leaves none behind. A module holding a ClinVar snapshot therefore carries the record
  even when nothing is contested: the empty pair is the claim *we asked, and nothing here is
  contested*, which is a different claim from the absent pair a run with no authority to ask leaves.

  **The tautology is decided per leg.** Where a module's `clin_sig` was drafted out of a snapshot it
  would be compared against and has not moved since, that authority is not consulted at all and states
  nothing — a call recorded there would agree with the module by construction. But the *check* is
  skipped only when every leg is hollow or unasked: a module drafted from ClinVar still gets a real
  comparison out of PubMind, and throwing that away to suppress the hollow half is the error
  `enrich_pgx` already made once. `is_tautological_leg` states the conjunction once and reads the
  checked column out of `DRAFT_PROJECTIONS`, so § C's drafter needs no edit here.

  **Several PVIDs over one allele fold to one call, camp guard first.** PubMind consolidates on
  extracted text, so one allele carries several records whose verdicts disagree — 35,742 disagreeing
  keys in the measured file. Where they straddle the pathogenic/benign line the answer is
  `conflicting`, the vocabulary's own word for it, in the camp that opposes nothing; folding by
  severity there would silently answer `pathogenic`, a winner picked by an ordering nobody defined.
  Within one camp the fold is the shared normalizer's own severity rule, the same one that resolves a
  composite token. Confidence is withheld unless exactly one record stands behind the call, and the
  multiplicity is counted on the record rather than discarded.

  **`authority_precedence:` is recorded and computed with by nothing.** One optional ordered list in
  `module_spec.yaml`, beside `weighting:`/`authorship:`, saying whose call the curator weighted while
  deciding — machine-readable so a consumer can see the stance, and read by no tier. Two modules
  differing only in it compile to byte-identical parquets with the same `content_signature` and the
  same `artifact.digest`, which is the property the tests assert rather than a round trip of the
  value. **Nothing resolves a split**: no `majority`, no consensus call, no resolved winner, because
  choosing between a declared order and a majority needs a weighting model this workspace has
  declined to invent three times.

  **Warning-tier in both modes, escalating in neither** (`@clinsig-never-escalates`), with more force
  at two authorities than at one: a disagreement with a literature miner's aggregate is a statement
  about that extraction's limits at least as often as about the module, the measured corpus join
  agreed 62 % of the time, and `discordant` is a fact about the field rather than a defect in the
  module. A run that found nothing contested reports no zero, and a run that could not put the
  question writes nothing at all.

- **RM85 — a recorded release, compared against the one its source publishes now.**
  *(`just-dna-enricher`, plus one `VALID_VERIFICATION_CHECKS` member in `just-dna-format`.)*
  `SourceRow.dataset` has recorded which release a module's rows came from since RM4, and two things
  read it — the tautology skip, and `withdraw_stale_dataset` when a module ends up mixing two. Neither
  answered *"ClinVar has published since you drafted this"*, which is the actual trigger for a
  source-refresh pass, so an author who had forgotten and a curator who inherited the module were both
  on their own. `currency.check_dataset_currency` is that comparison, run at the end of `enrich()`,
  attested as `dataset_currency`, switched by `--verify-datasets/--no-verify-datasets`.

  **A comparison, not a column.** The column-shaped repair — a field saying what this module was made
  from and what would age it — was refused one table over in RM71 for restating `dataset` and then
  rotting where `dataset` is maintained. This reads `sources.csv` and writes nothing at all; repairing
  a stale label is a re-draft, which is an author's decision and a different command.

  **Three states, and the third is the item.** `behind` is `True` (the source has published since, with
  both labels named), `False` (still current) or `None` — nobody could ask. `--offline` is where that
  bites: an offline run makes no request, so every recorded release is `unchecked`, never *up to date*.
  `subjects` counts the legs asked **and** answered comparably, an unaskable source is named in the
  record's `detail` rather than counted, and with no leg settled the pass records a skip rather than
  `ran(0, 0)`. Comparability is a withhold of its own: `clinvar_dataset_label`'s digest form and its
  stated-date form name one release space in two spellings, so a digest against a date is
  *uncomparable*, not behind.

  **Severity follows the mode, over the superseded set alone.** `strict` refuses on a release the
  source has moved past and never on an unchecked one — escalating an unreachable source would make
  `--offline --strict` impossible forever over something no author can edit, which is the
  `unreachable_rsids` rule.

  **One probe ships: ClinVar.** It is the only source this tier can ask for a release label in the
  namespace it already records — the live VCF's `##fileDate=`, read through the same function
  `clinvar_build` uses on a downloaded file, because two spellings of one label would not fail, they
  would simply never match. The stream is abandoned after 256 kB rather than sending a `Range` header a
  server may ignore. Every other source reports `unsupported`, and `PROBE_SOURCES` is derived from the
  registry rather than restated beside it.

  It is **`--rederive`'s cheap neighbour** — the same *has the world moved* question asked about the
  release label instead of the rows, at one request per source — so ENRICHER § `rederive` now says to
  put it first. And it cannot agree with itself: the rows compared are the ones on disk before this
  run's commit, and the licence rows `enrich()` writes are at the `resolution` layer with no `dataset`
  at all.

- **RM130 — a contested clinical call now has a name to act on, and a key that survives five
  authorities.** *(`just-dna-format` + `just-dna-compiler` + `just-dna-enricher`; two new optional
  derived tables, three new closed vocabularies, one new warning code.)* The ClinVar cross-check
  reported *twenty findings of 141,616 subjects* and kept none of the twenty: they reached a logger
  and nothing else, so an author could read the number and not act on it. `clin_sig_concordance.csv`
  is those subjects, named and joinable, keyed `(variant_key, genotype)` — genotype because the
  comparison is of an authored call for a genotype, and a table keyed on the variant alone collapses
  two authored calls that disagree with the archive differently. Beside it
  `clin_sig_authority_calls.csv` carries what each authority actually said, keyed
  `(variant_key, genotype, authority)`.

  **The shape is RM134's, not the one RM130 first decided, and the swap is the interesting part.** The
  original record carried "the authored value, the source's value" and named its authority in a
  *field* — `ClinSigConflict.clinvar` — which would have cost a key change or a retype the moment a
  second archive arrived, one item later in this same release. P3 reserves both for a major. So the
  parent row carries an agreement *state* instead: `authority_concordance`
  (`concordant`/`discordant`/`single`/`none`/`unchecked`) and `authored_position`
  (`matches_all`/`matches_some`/`matches_none`/`absent`/`unchecked`), two orthogonal closed
  vocabularies that are five members at two authorities and five at five. A single vocabulary was
  drafted and failed a stress test at five sources because its members named the authority inside
  themselves; the root cause was one field carrying two axes, which is the Principle 5 anti-pattern
  and the combinatorial growth was its symptom.

  **Nothing resolves a split.** With five authorities in a two-against-three disagreement, precedence
  names one winner and majority names another, and choosing needs a weighting model this workspace has
  declined to invent three times. There is no `majority` column, no consensus call and no resolved
  winner anywhere in the tables or the manifest block. Confidence is likewise not normalized across
  authorities — a gold-star count and a literature miner's evidence-depth count are different
  instruments — so the detail row carries the published value with `confidence_unit` beside it, and the
  model refuses a magnitude with no instrument named.

  **A conflict is a question and an `overrides.csv` row is the answer.** The record joins the overlay's
  covered set, taking it from seven to eight, and it is in for a different reason from the other seven:
  not because it carries curation to lose — it carries none and is rewritten whole on every run — but
  because answering a contested subject is what an overlay row *is*. The paired detail table stays out
  by name: the author answers the question and does not get to rewrite what an archive published. The
  table's documentation and the new `clin_sig_concordance_contested` warning both name `overrides.csv`
  and never `provenance.json`'s `outranks`, steering new authors onto the side of the succession that
  survives 1.0. The warning is **actionable rather than carried**, unlike its neighbour
  `verification_findings_recorded`, because it counts the post-overlay rows — so writing the answer
  clears the finding, and `overlay_rows_suppressed` reports the removal so nothing goes quiet. It never
  escalates under `--strict`, for the reason the check beneath it does not: half the time the archive
  is the stale side, and escalating would have this format arbitrate a clinical dispute.

  Two smaller things travelled with it. `_CLIN_SIG_CAMP` moved out of `clinical.py` into the new
  `concordance.py`, because the record and the two-way check must draw the opposed-versus-differing
  line in one place — two maps for one distinction is how a drift in our own code comes to read as a
  disagreement between two archives. And an honest note that came out of building it: at a single
  authority every reported conflict is `opposed` by construction, since the check only fires where both
  sides are opinionated and `pathogenic`/`benign` are the only opinionated camps, so
  `_clin_sig_detail`'s differing-but-not-opposed group has no producer today. It gets one as soon as two
  authorities can disagree with each other while neither contradicts the module, which is what the
  record is shaped for.

- **RM131 — the warnings channel says what each finding is, and whether an author can clear it.**
  *(`just-dna-format` + `just-dna-compiler`, plus the deprecated resolver in `just-dna-enricher`; a
  structure change to a surface that already ships.)* `ValidationResult`, `ClosureResult` and
  `CompilationResult` all carried `warnings: list[str]` with no code, no count and no way to tell a
  finding an author *can* clear from one they cannot. A compile of a 190-row module returned roughly
  **14 kB** of prose, and `strict=false` does not help — it changes what counts as an *error*, not how
  much the channel carries — while every document on both sides of this seam tells an author that
  warnings on a green run are the real output.

  **The answer was already being computed and spent on severity alone.** `_BLAME_TIER`/`_BLAME_ROW` is
  literally *whose limit this is*, and its own comment says "blame decides severity and nothing else";
  `_closure_warning` reaches the same distinction from the other end and says so in prose.

  **Two derived fields beside `warnings`, which is unchanged down to the byte.**
  `compilation.carried` is the subset **no edit to the spec directory can clear** — a limit of this
  tier or a fact of a source — so a consumer subtracts it to get the actionable set;
  `compilation.warnings_summary` is `{code: count}` over `vocab.VALID_WARNING_CODES`, with the values
  summing to `len(warnings)` so the digest accounts for the whole channel rather than the part somebody
  remembered to key. Both ship on all three result types too, on every path including a failed compile.
  `manifest.json` sits outside `artifact.digest` (a Merkle root over the parquet `FileEntry` list, and
  that is the mechanism — not a slot in `ARTIFACT_PARQUETS`, which name-sorts), so neither moved a hash
  on any published module.

  **A code names the finding, never the emission site**, because a code derived from where the function
  lives is renamed by a refactor and a published key is permanent within a major (P3/P6). One code
  carries one remediation: two sentences cleared by the same edit share a code and the sentence says
  which cell (the weight-sign pair, the five orphan fact tables), two cleared differently do not.
  Sixty-eight members, nine of them carried.

  **The audit was the real cost and was done once.** Every emission site across three tiers now names
  a code — the ~29 named-list appends in `compiler.py`, the `findings`/`messages` collectors a survey
  of `.append` cannot see, the two `.extend` sites that reach into `binning.measurement_shape_warnings`
  and `deprecation_warnings`, `validate_bins`, `overrides.apply_overrides`, `compiler/resolution.py`,
  and the deprecated DuckDB resolver in `enricher/resolver.py`, whose warnings land in the same
  `manifest.compilation.warnings` as everything else. The three sites that *reformat* a message from
  another tier go through `findings.restate`, which is the one operation that carries a code across a
  rewrite; every other string operation on a finding returns plain prose by construction.

  **`classify` has three answers and no flag: derive, withhold, refuse.** A `warnings_summary` with a
  catch-all key is the rejected repair wearing a different hat — it silently omits what nobody
  classified, and the reader takes the digest as complete. But refusing outright was wrong in the other
  direction: `CompilationResult(warnings=["prose"])` has been legal since 0.6, so an unclassified
  channel now **withholds** (an empty pair, which reads as *not classified* rather than as
  *complete and short*), and only a *part*-classified channel — which no legitimate caller can produce
  — raises. That also keeps a raise out of `_build_manifest`, which runs after every parquet is on
  disk, where it would have left an output directory with no `manifest.json` beside them. The published
  contract is therefore *either empty or accounting for the whole channel*, stated in both field
  descriptions; a supplied pair is checked against the channel, since a wrong claim is worse than a
  withheld one.

  **The guards are equalities over walked sets, and one of them was a hole until a mutation found it.**
  `test_warning_codes.py` asserts the emission sites against the vocabulary in both directions (a code
  with no emitter and an emitter with no code both fail), and the corpus half runs every reference
  example through both entry points, which is what catches a message that lost its code on the way
  rather than at its site. The receiver names are themselves a registry now: a hand-typed list omitted
  `lines`, which `_carried_vrs_warnings` collects into, and stripping that site's wrapper passed the
  guard — so the declared set is checked for equality against the receivers actually derived from the
  source, with the channel/refusal split declared beside it because one builder feeds both.

  **The transport stays `list[str]`.** `findings.CodedWarning` is a `str` subclass, so every `.extend`,
  every `if w not in all_warnings` de-duplication and every consumer already grepping a phrase keeps
  working untouched — including the de-dup-by-message that lets a check run in both `validate_spec` and
  `compile_module` and publish one line. Pydantic flattens the subclass at a model boundary, which is
  right for the published surface and fatal for a caller that keeps building on it, so `compile_module`
  and `close_module` seed from an internal `_validate_spec` that hands the classified list back beside
  the result. That trap is pinned by a test rather than left in a comment.

  **The suppression record rides the same channel (RM124 × RM131).** A row removed by a `suppress` was
  invisible in the build product — absent, with no trace of why — so the overlay now says so, one line
  per **reason** with a count, which is what `reason` being a required column buys. Counted over the
  *overlay's* rows and never over the rows removed: after `reverse_module` the derived table is already
  post-overlay, so an effect-based count would say a number on lap 1 and vanish on lap 2, moving a
  published field between a module and its own round trip. Proved against the real
  compile → reverse → compile path, not argued.

  **RM126's sweep gets the discriminator its own comment promised.** `sweep.compare_module` reports
  `carried_added` beside `actionable_added`, read off the after-manifest's `carried` rather than
  re-derived from prose. `axes["warnings"]` deliberately still fires on any movement — narrowing it
  would make a published axis mean something other than what every record already written claims — and
  a pre-0.7 manifest reports every addition as actionable, the safe direction, since calling an
  unrecorded finding carried would tell a reader that something fixable is not. Both new fields join
  `compilation.warnings` in `EXCLUDED_MANIFEST_FIELDS`, because they are derived from it and move
  exactly when it does.

  **Repairs rejected, recorded so they are not re-proposed:** a plausible code set shipped unattended
  (the container is free, the vocabulary is a one-way door); codes derived from the pinned phrase
  catalogue (partial by construction); codes derived from the emission site (a refactor renames a
  published key); a cap, a truncation or a verbosity flag (all three hide findings, and the author with
  the most warnings most needs the hidden ones); a new metainfo artifact (the channel already ships and
  is outside the digest).

  **Two consequences recorded rather than left to be discovered**, both in COMPILER.md beside the
  catalogue: the code vocabulary is closed, so a consumer pinned to an older `just-dna-format` refuses
  a manifest carrying a code added later — the standing cost of every closed vocabulary on a published
  field here, and "additive" describes the writer; and `carried` holds full message text, which grows
  the channel **1.84× across the reference corpus** (1.96× on `pathogenic_clinvar`). The second is the
  shape the item decided rather than an oversight, and the three cheaper encodings are weighed as
  **RM138** instead of being taken unilaterally. → [COMPILER.md § Warning texts a consumer keys on](COMPILER.md)

- **RM124 — `overrides.csv`, an authored overlay over the derived tables.** A correction to a
  derived row now lives beside the spec rather than inside the file, so `resolution.csv`,
  `frequencies.csv`, `gene_metrics.csv`, `gene_validity.csv`, `clinical_assertions.csv`,
  `literature.csv` and `gwas_effects.csv` become pure build products — `derived = f(source, overlay)`.
  Columns are `table`, `subject`, `member`, `field`, `operation`, `value`, `reason`, `decided_by`,
  `decided_at`, with **`reason` required**: that is what makes the table a record rather than a knob.
  Operations are `update` / `insert` / `suppress`, keyed `(table, subject, member, field)` with **one
  `member` column whose meaning the named table fixes** rather than a per-table key grammar. An empty
  `member` on a grouped table is group-scoped for `update` and refused for the other two. An `insert`
  is written as several rows sharing `(table, subject, member)`, one per field, and lands at the end
  of its subject's group in overlay order, because parquet bytes depend on row order.

  **What it costs an existing module: nothing.** The table is optional, an absent optional table
  contributes nothing to `content_signature`, and a module that carries no overlay carries no
  `overrides.parquet` either, so no published module's identity moves on either axis. (Its slot in
  `ARTIFACT_PARQUETS` is not what protects them: `artifact_digest` name-sorts the listing before
  hashing, so tuple position is invisible to the digest.) The overlay is authored
  input, so when a module carries one it is inside `content_signature` and byte-hashed into
  `manifest.inputs` — editing a correction un-closes a module, which is correct.

  **What it costs a second pass: also nothing, and that is the point.** Merge-not-clobber's *behaviour*
  is unchanged — a re-run still gap-fills rather than re-asking every subject — but a recorded row now
  carries no authored content, so a full re-derivation (`rm` plus a re-run) is free. Every writer of a
  covered table says so in its docstring. `licensing.csv` / `sources.csv` is deliberately outside the
  covered set: it has its own merge path and is the one derived table a human is told to write.

  `reverse_module` emits the post-overlay derived tables **plus** the overlay, so the overlay applies
  twice and the fixed point is checked by test rather than assumed — it holds because all three
  operations are idempotent set operations, which is why there is no `previous_value` column. One
  consequence stated rather than hidden: **no operation reports its own no-op**, because after a
  reverse all three no-ops are true of a healthy module, so a `suppress` with a typo'd subject does
  nothing and cannot warn. Two warnings do exist and are pinned in
  [COMPILER § warning texts](COMPILER.md#warning-texts-a-consumer-keys-on) — an `update` reaching no
  row, and an overlay naming a table the module does not carry.

  `ProvenanceItem.outranks` still stands and the duplication is stated in
  [SCHEMAS](SCHEMAS.md#the-authored-overlay-07-rm124--overridescsv) rather than hidden; the unification
  is **RM135** on the 1.0 tracker, and 0.7 emits no deprecation warning because an author warned off
  `outranks` today has nowhere to go.

  **Cross-repo:** `just-dna-registry` needs `overrides.csv` added to `SPEC_DATA_FILES` /
  `RECOGNIZED_SPEC_FILES`, or the file is dropped on the next re-publish — the way `licensing.csv` was
  lost before their 0.16.2. Recorded in [INTEGRATION_0_6.md](history/INTEGRATION_0_6.md).

- **RM83 — closed, not shipped.** Dissolved by RM124 rather than argued down: with the corrections in
  the overlay there is nothing inside a sidecar to preserve, so the `--refresh` command it asked for
  has no problem left to solve and the drift detection it wanted falls out of an ordinary
  re-derivation. Its residue shipped as `enrich --rederive`, in RM128's entry below. See
  [ROADMAP_HISTORY](ROADMAP_HISTORY.md#rm83--a-derived-sidecar-can-only-be-refreshed-by-deleting-it-which-discards-the-overrides-it-exists-to-hold).


- **RM128 — an enrichment run is a transaction, and it holds a lock, reports progress, and can
  re-derive.** *(`just-dna-enricher`; no schema, no manifest field, no vocabulary — a new module, three
  keyword arguments and two flags.)* `enrich()` persisted nothing until its tail, so a run killed at
  minute 29 had written **zero bytes**. The obvious repair, checkpointing the table as it goes, trades
  away a property somebody may be relying on — that a refused `strict` run leaves the module exactly as
  it was — and the trade turned out to be unnecessary.

  **Durable staging beside the target, plus an atomic commit at the gate.** Each live link's answer is
  written to `.<name>.staging/answers.csv` beside `resolution.csv` as it arrives; the table itself is
  still written once, at the bottom, by a writer that renames into place. Same-directory staging is the
  correctness condition rather than a convenience: `os.replace` is atomic only within one filesystem,
  so staging beside the target makes a cross-device move structurally impossible instead of merely
  avoided. What is staged is the **raw answer**, never the assembled row — the hosting filter, the
  pseudoautosomal selection, `locus_index` and the minted ids all recompute — so a resumed run
  reproduces the table an uninterrupted one produces, which is the item's P7 obligation and has a test.

  **A refused `strict` run commits nothing**, now as a written promise rather than an accident of
  statement order, asserted on the bytes on disk of a pre-existing table. `--keep-staging` leaves the
  staged answers after a successful commit, for debugging; the default removes them. Not
  mode-conditional: `write` gates the persistence machinery whole, so it means one thing everywhere.

  **`flock` on the spec directory, non-blocking, no lockfile.** Two concurrent runs were
  last-writer-wins over a merge with neither knowing, and a zombie run once overwrote a restored 330-row
  table with 162 rows that then validated, closed and compiled green. A lockfile left by exactly the
  kill this item is about would block every subsequent run, and the staleness rule that would fix it is
  a clock; `flock` dies with the process. A second run refuses with a pinned message. **The degradation
  is documented, not silent** — no `fcntl`, or a filesystem answering `ENOLCK`/`EOPNOTSUPP`, logs that
  the run is not excluded from a concurrent one. `flock` is untested here on the network filesystems a
  consumer may use.

  **`progress: Callable[[int, int], None] | None`, reporting `(done, total)` over SUBJECTS.** The
  incident is an idle timeout — both reported runs died at 1800 s with essentially every variant
  resolved — so the caller needs a keepalive with monotonic progress. That rules out phases (a
  29-minute phase emits nothing) and links (whose total is unknown until resolution finds them). No
  protocol: two integers, no object, no event vocabulary to keep working forever.

  A staged answer is honoured **only if the link that produced it would run this time** — the seeding
  reads the same two booleans that gate the live blocks — so a `--no-gnomad` or `--offline` resume does
  not stamp a row a first run with those flags could never have written.

  **`--rederive` is RM83's residue, and it composes rather than adding machinery.** It re-asks every
  recorded subject and names the ones that came back different — MODULE_LIFECYCLE § 5.1's canary,
  finally performable. `None` means nobody re-derived and `[]` means nothing moved; only a real
  difference prints. **A recorded subject the sources could not be asked about keeps its rows**, or
  re-deriving would be a way to shorten the table — the reported incident wearing a new flag. The
  **A re-derivation resumes only another re-derivation**, because a gap-filling run's staged answers
  are, after its commit, exactly what produced the recorded table — seeding them would compare the
  table against its own provenance and report a clean bill for the subjects being re-checked. The
  honest limit is stated with it: `rm` plus a re-run re-derives just as correctly and reports nothing,
  because it destroys the old values before the fresh ones arrive.


- **RM126 — a release now declares what it changed about compiled output.** Principle 3, as amended
  on 2026-08-21, lets a corrected derivation ship in any release but never *silently*: each release
  declares its corrections, readable offline and without recompiling. No such channel existed, so the
  charter named a surface that was not there. This is the one item of the 0.7 round that was owed
  rather than offered.

  **`just_dna_format.release_records`** carries a static table of per-release records and a pure
  `needs_recompile(compiled_under, current)` over it — pydantic-only work in the tier every consumer
  already has. Five axes per record (`parquet_schema`, `parquet_bytes`, `content_signature`,
  `manifest_fields`, `warnings`), each tri-state, **plus the declared correction-versus-addition
  split** — the half no diff can compute, since only the person who fixed the bug knows whether the
  stored value was *wrong* (`stats.genes`) or merely *absent* (`curator`).

  **Deliberately not a `should_rebuild` verdict.** The same fact costs a registry an immutable PATCH
  and a local cache a free rebuild, so the decision is the consumer's and only the fact is ours. The
  per-axis breakdown stays exposed underneath the declared flag.

  **Intervals compose as a union over `(a, b]`**, walked down each record's `previous` link — linear
  storage rather than O(releases²), *moved-and-moved-back still reads as moved*, and, load-bearing
  rather than incidental, **the interval from a version to itself is empty**. That last property is
  what stops an unattended sweep minting a fresh PATCH every run forever, and a field-keyed or
  latest-known-defect shape would not have it.

  **Unknown is a state, never an empty result.** An interval the installed table does not cover
  answers `None` per axis under Kleene semantics, and so does a downgrade. Without it the surface
  would be worse than nothing, because a consumer would stop recompiling on the strength of a silence.

  **`compilation.warnings` gets its own axis, outside the set that drives a recompile.** It is a
  published manifest field and RM131/RM134 both move that channel in 0.7, so folding it into
  `manifest_fields` would report *a manifest field changed* on essentially every module in a catalogue
  for a reworded message. It cannot join `compiled_at` in the excluded set either, because a **new**
  warning can be a real signal. RM131's `carried` split is the discriminator that will make the two
  decidable; the seam is `sweep.compare_module`, which keeps added and removed warnings apart for it.
  `SpecRow.needs_upgrade` is computed over authored row content and a warning never touches one, so no
  warning change can flip it — verified, not assumed.

  **The roster ships beside the table** (`AUTHORED_ROW_DERIVED_FIELDS`): which manifest fields are pure
  functions of the authored rows, so a consumer can recompute the current answer from stored inputs
  with `spec_tables` and `module_stats` instead of consulting the table at all. **Its boundary is
  conditional and the condition rides on the entry**: `compile_module` re-derives `stats` over the
  survivors only when the symbolic-allele drop removed something, so a module that lost the sole row
  naming a gene legitimately disagrees with a recomputation, permanently. `compilation.dropped_rows`
  (2026-08-24) is what makes that checkable rather than merely stated.

  **`just-dna-compiler sweep`** is the instrument, and it exists so this never becomes the hand-kept
  per-release map everyone agrees it must not be — the defect wearing a public name. It compares two
  trees of compiled output built from **one** spec root, and with `--release` it runs the gate: a
  measured movement that no record declares **fails**, so the measurement forces the declaration. The
  gate belongs to the bump → `uv sync` → tag sequence rather than to the test suite, because it needs
  the previous release installed.

  **Backfilled by measurement, not by memory.** Both shipped records were produced on 2026-08-28 by
  compiling all sixteen `reference_examples/` from one spec root under each *published* 0.6 release.
  `0.6.0 → 0.6.1` moved nothing — recorded as a **measured zero with its denominator**, never silence.
  `0.6.1 → 0.6.6` moved the parquet schema and bytes on 10 of 16 (RM120's `curator` column growing
  `studies.parquet`), a published manifest field on 9 (`stats.genes`/`stats.gene_count` on seven,
  RM121; `literature.quotes_unchecked` on three, RM119) and `content_signature` on **none**. Six moved
  a published, indexed manifest field with *both* hashes byte-identical, which is precisely the case a
  digest comparison, a signature comparison and a `revalidate` all correctly call *no change*. Only
  `0.6.0`, `0.6.1` and `0.6.6` reached PyPI in that line, so those are the only intervals a stored
  artifact can name; everything older stays honestly `unknown`.

  **Scope v1 is compiler-derived outputs, said out loud.** Enricher-side outputs are **unmeasured**,
  which is not the same claim as unchanged. And this coexists with a consumer's own recomputation
  probes rather than replacing them: we state what a release did, they check what a specific stored
  artifact says, and the two fail differently.



- **RM70 — a star-allele module can state CPIC's core assumption.** *(`just-dna-format`; no compiler
  change — the parquet schema and the reverse writer both derive their columns from the model.)*
  `requires_callable` was a
  `VariantRow` column, so `haplotypes.csv`, `pharm_variants.csv` and `diplotypes.csv` had no way to
  record the one thing a consumer most needs before trusting a `*1/*1` result: CPIC assumes a position
  it did not call is reference — literally `requires_callable=false` — and the assumption lived only
  in the upstream's prose. The optional tri-state column now sits on **`HaplotypeRow` and
  `PharmVariantRow`**, the two PGx tables that *name a locus*, so the claim is about a position the
  row itself states.

  **Not on `DiplotypeRow`, and `callable_from` did not travel.** A diplotype names a star-allele pair,
  not a locus; the same column there could only mean "the variants defining these two haplotypes were
  callable", which is a fact about `haplotypes.csv` restated one table over, free to drift the moment
  a definition is edited. `callable_from` stays `VariantRow`-only because the two are different axes —
  one says a proof is required, the other says where the proof lives — and a curator can state the
  first from the source's prose with no basis for the second. Declaring it once in `module_spec.yaml`
  was refused for the reason RM36 and RM32 already paid for: the verdict is per locus, and CYP2D6
  holds a SNP-defined allele beside a structurally-defined one inside one gene.

  `reference_examples/cyp2c9_warfarin_grch37` — the module the gap was found against — now populates
  the column on both tables and exercises all three states. Its `haplotypes.csv` records CPIC's
  assumption verbatim (`false` on both defining SNPs); its `pharm_variants.csv` is keyed on genotype
  and so splits: the reference-homozygote rows require a callability proof, the rows naming an
  alternate allele do not, and the rows whose reference allele the module never resolved are left
  **blank** rather than guessed. That answers the consumer ask for `requires_callable` "populated
  somewhere real, to try the round trip against" on its PGx half. The module was re-closed, so its
  attestation binds the new bytes.

  Optional with respect to every module published before it: `content_signature` normalizes with
  `exclude_none`, so a spec that never writes the column hashes exactly as it did. `artifact.digest`
  does move for any module carrying either table, which P3 says is not by itself a reason to defer.

- **RM133 — the card subtitle gets a home a registry can amend.** *(`just-dna-format`; Principle 4 deliberately untouched — the closure binding is exactly what it was.)*

  **Package: `just-dna-format`.** Additive under Principle 3 — two new constants and one new number, no
  authored field, no schema change, no parquet column, nothing invalidated. Principle 4 is deliberately
  untouched: the closure binding is exactly what it was.

  - **`normalize.PRESENTATION_AUTHORITY_KEYS = frozenset({"short_description"})`** — a second
    registry-owned key family beside `IDENTITY_AUTHORITY_KEYS`, with
    **`PRESENTATION_AUTHORITY_REASONS`** mirroring the identity map. Separate sets because ownership and
    presentation are different reasons for a key to be registry-owned and a consumer may stamp one
    without the other; **one stripper** — `strip_authority_keys` takes either family or their union, so
    there is one path and not two.
  - **`normalize.SHORT_DESCRIPTION_MAX_CHARS = 120`** — the card-subtitle calibration, published here
    rather than guessed at downstream. It **refuses nothing**: no model carries it as a `max_length`,
    `Display.description` stays unbounded on purpose, and absent the key everything behaves as before.
  - **Why this and not a smaller binding.** Rewriting `module.description` moves no `content_signature`,
    no `artifact.digest` and no fact signature, and still drops the closure, because `manifest.inputs`
    covers the raw bytes of `module_spec.yaml`. The binding stays as it is — an attestation answers *is
    this the same document a named person signed off*, and a partition along `content_signature`'s line
    would make a closure transferable across a rename. A `short_description` field on `ModuleInfo` is
    refused for the same reason: every key in the spec is on the un-amendable side.

  **For `just-dna-marketplace` and any other publishing registry — this is the integration note.** Store
  `short_description` in your own record beside the module, never in `module_spec.yaml`. Import the two
  constants from `just_dna_format.normalize` and strip the union before handing a block to our
  validator: `strip_authority_keys(block, IDENTITY_AUTHORITY_KEYS | PRESENTATION_AUTHORITY_KEYS)`. The
  stored bytes then never move, so `manifest.inputs` still matches, `verify_manifest(check_inputs=True)`
  still passes and a closure over those bytes still stands — **your `amend_display` endpoint is not gated
  on us**. Read the ceiling off `SHORT_DESCRIPTION_MAX_CHARS` rather than hardcoding 120; enforcing it is
  yours to do, since we bound nothing. Nothing is retroactive: the seven published modules met every
  requirement that existed and are untouched. On the CLI, `--strip-identity` still means identity alone;
  the second family is `--authority-key short_description`.

- **RM71 — the drafted-genotype worklist is re-requestable from the command that produced it.**
  `draft-panel` leaves `genotype` as the placeholder, correctly, and reports the alleles the author
  must write it from in one uncapped line per open row. That report used to be scoped to the rows a
  single run *added*, so a second run added nothing and therefore said nothing, and the alleles could
  not be asked for again. The worklist now covers **every row in `variants.csv` whose `genotype` is
  still the placeholder** — refused rows were never written and settled rows no longer carry the stub,
  so the earlier narrowing survives on a better basis — and `draft-panel --dry-run` obtains it without
  appending anything, meaning what it means on `draft`. The `state`-placeholder line moves with it,
  because it reads as "these rows *also*". An open row this run holds no record for has its alleles
  **withheld** and is named by gene in one aggregated line rather than guessed at or silently dropped
  from the count; the line says only that nothing this run selected covers them, since the usual causes
  (another gene, a tighter `--clin-sig`/`--min-review-stars`) are not ones the pass establishes. A
  scaffolded template row — the placeholder in `rsid` as well as `genotype` — is not drafting work and
  stays out of both lists. No schema, no cell filled,
  no digest moved. The 0.7 proposal recorded `draft-panel` as *lacking* `--dry-run`; it has had one
  since 0.5.1, so that half of the item was already true and is now pinned by a test over the whole
  drafting family rather than asserted.

- **RM134 § A — the PubMind snapshot, and one significance normalizer.** *(`just-dna-enricher`; nothing in the format or compiler tiers moves and the compile path imports none of it.)*

  **Package: `just-dna-enricher`.** Additive: a new module, a new snapshot kind and two new commands.
  Nothing in the format or compiler tiers moves, no schema field is added, removed, promoted or retyped,
  and the compile path imports none of it. Decided in
  [PROPOSAL_0_7 § RM134](proposals/PROPOSAL_0_7.md); the evidence is
  [PUBMIND_ASSESSMENT.md](PUBMIND_ASSESSMENT.md).

  - **`clin_sig.normalize_clin_sig` is now the one raw-significance → `VALID_CLIN_SIG` fold**, moved out
    of `clinvar_build._normalize_clin_sig`, and **two defects were fixed on the way out**. Its map keys
    are underscored because that is ClinVar's spelling; PubMind spells the same concepts with spaces, so
    `Uncertain significance` and `Conflicting` both fell through to `other` while ClinVar's
    `Uncertain_significance` and `Conflicting_classifications_of_pathogenicity` mapped correctly — two
    sources that agree, reported as disagreeing. Repaired with a whitespace→underscore step in the
    tokenizer (an identity on every existing key) and a bare `conflicting` key. **No ClinVar answer
    changes**, which is asserted as an equality over the walked map rather than spot-checked. A second
    hand-written map was the rejected repair: the concordance check RM134 § B builds compares two
    *normalized* calls, so a drift between two maps would report a disagreement between our own tables.
  - **A whitespace-only or token-less significance value is now `not_provided`, not `other`.** "The source
    states no classification" and "the source stated something we do not model" are different answers and
    only the second is a disagreement. No ClinVar `CLNSIG` takes that shape, so nothing built to date
    moves.
  - **New: `just-dna-enricher pubmind build`** (`[dev]`, `polars`) — the ANNOVAR-redistributed
    `hg38_pubmind_db.txt.gz` → `data/pubmind.parquet` + `release.json`, byte-reproducible across rebuilds.
    Columns are `chrom, start, ref, alt, pvid, clin_sig, clin_sig_raw, pathogenicity_score, confidence,
    derivation`; the significance names are **unprefixed**, matching the ClinVar snapshot, because one
    column vocabulary across every snapshot is what lets a later check read N authorities with no
    per-source mapping. `pathogenicity_score` is nullable and null means *not computed*, never 0.0;
    `confidence` is PubMind's own 0–3 and is deliberately not normalized against `review_stars`.
  - **Every dropped row is counted, as an equality over a walked registry.**
    `input_rows == record_count + sum(dropped.values())` over `PUBMIND_DROP_REASONS` — `off_target_chrom`,
    `non_acgt`, `ref_equals_alt`, `multi_substitution`, `identical_duplicate`. A codon block differing at
    exactly one base is decomposed onto it (`derivation=codon`); one needing two or three simultaneous
    changes is dropped, because it asserts a change to the protein rather than to a genotypable position.
    Length-changing rows are kept and stamped `derivation=indel`: upstream left-normalization is
    unverified, and a consumer must be able to exclude them without re-deriving why.
  - **A bad cell and a bad row are different outcomes.** A row with no PVID or an unreadable `Start` is
    dropped and counted (`no_pvid`, `unparsable_position`) — the PVID is the record id everything here is
    keyed on, and a null one would have merged distinct records under `identical_duplicate` as well as
    crashing the emit sort. A malformed `pathogenicity_score` or `confidence` withholds *that value* and
    keeps the row, counted in `unparsable_score` / `unparsable_confidence`. `NaN` and `inf` count as
    unparsable rather than being stored (`float()` accepts both), and a non-integral confidence is
    withheld rather than truncated to a count the source never stated.
  - **`download_pubmind_table` raises `PubMindUnavailable`**, a subclass of `PubMindBuildError`, so a
    moved bulk URL surfaces as this tier's type rather than `httpx`'s and one `except` arm covers both an
    outage and a malformed table. The subclass makes a caller's `except` order load-bearing.
  - **A contested coordinate keeps every PVID as its own row.** Consolidation into a PVID is keyed on the
    text the model extracted, never on a coordinate, so one variant fragments into records whose verdicts
    disagree. Collapsing them was rejected: it needs an ordering nobody defined, which is `mode()` over an
    unsorted group. `release.json` records `multi_pvid_keys`, `max_pvids_per_key` and `contested_keys`.
  - **New: `just-dna-enricher pubmind publish`, which refuses and says why.** On the PharmVar precedent,
    with a different reason: PharmVar's bytes arrive under terms that bar passing them on, PubMind's under
    **no stated data terms at all**. The command exists rather than being absent, because a missing command
    reads as an oversight somebody will helpfully add. The refusal text is pinned by a test.
  - **`PUBMIND_TERMS` records `None` on every licence axis**, and the nulls are load-bearing: null means
    *the terms could not be established*. Unknown terms **warn and never gate** — `taints_commercial_use`
    requires `commercial_use is False` — so a module carrying PubMind values compiles, lands `pubmind` in
    `manifest.sources.unknown_terms_sources`, and drives the module-wide verdict to `None`: undetermined,
    never permitted. That is also why `pubmind build` has **no `--use` flag**: `check_declared_use` returns
    a skip for every declaration, so the gate would refuse every build and the flag would do nothing.
  - **New cache: `pubmind/`, `$JUST_DNA_PUBMIND_CACHE`**, with `resolve_pubmind_reference` and
    `default_pubmind_cache_dir` and deliberately **no `ensure_pubmind_snapshot`** — a refused publish means
    no repo to provision from. `cache status` lists it as build-your-own.
  - **Fixed a counted-prose assertion that a correct addition broke.**
    `test_every_resolver_and_default_dir_takes_the_off_switch` asserted `len(named) == 12` with "expected
    six resolvers and six default dirs" in its message, so the seventh snapshot failed it on arithmetic.
    It now asserts an equality between the two walked families keyed by snapshot name, which says
    something the count never did: no resolver is missing its default directory and none is orphaned.

  **Still open, and named rather than implied.** The ANNOVAR-distributed table's data terms are
  unestablished and only CHOP can settle them; the unblock action is to ask WGLab and CHOP's Office of
  Technology Transfer in writing. Whether the indel rows are left-normalized is likewise unestablished,
  which is what `derivation=indel` exists to let a consumer act on.

- **RM134 §§ C and D — drafting from PubMind, and the hint.** *(`just-dna-enricher`; nothing in the format or compiler tiers moves and the compile path imports none of it.)*

  **Package: `just-dna-enricher`.** Additive: one flag and two options on an existing command, one
  option on `hint variant`, a new provider module and a fourth `DRAFT_PROJECTIONS` entry. No schema
  field is added, removed, promoted or retyped, and no published module is invalidated. Decided in
  [PROPOSAL_0_7 § RM134](proposals/PROPOSAL_0_7.md); the evidence is
  [PUBMIND_ASSESSMENT.md](PUBMIND_ASSESSMENT.md).

  - **New: `just-dna-enricher draft-panel --source pubmind`** — a flag on the existing command rather
    than a `draft-pubmind` beside it. The two write the same rows into the same table from the same
    gene argument, so a twin command would carry a second copy of the genotype worklist, the
    placeholder guard, the dedup pass and the refusal summary — the four parts that are hard to get
    right. `pubmind_draft` therefore **imports** the ClinVar provider's machinery, `_open_stubs`
    included: scoping the worklist to `report.added` is the once-only defect RM71 removed in this same
    release, and a second copy of that rule is the one that goes stale. `draft-clinpgx` stays separate
    because it writes *different* tables.
  - **The gene map is ClinVar's own per-record attribution, matched at the exact position.** PubMind
    names no gene, so `--gene BRCA1` needs a gene→locus map, and this repo deliberately holds none —
    the compiler's gene/locus check is chromosome-granular for that reason. Every position ClinVar
    records for the gene is the universe, with **no** clinical or review filter, because filtering the
    map would narrow what PubMind is asked about while looking like a filter on PubMind's calls. A
    min/max span was rejected: it invents a boundary nobody defined and writes a `gene` cell that is a
    false claim wherever two genes overlap. Both snapshots are required and each absence names its own
    switch. The cost is stated rather than counted — **a PubMind verdict at a position ClinVar has no
    record for cannot be reached by gene at all**, and that class is not countable, since attributing
    it to a gene is exactly what there is no map for.
  - **Five withheld classes, each named at draft time, and the accounting is an equality over the
    walked reason set.** `PUBMIND_WITHHELD_REASONS` covers a contested key, a length-changing row, a
    call outside `--clin-sig`, a confidence below `--min-confidence`, and a confidence the source never
    stated — that last one its own class, because `None` is not 0 and reading an unstated confidence as
    0 invents a reading. `candidates == drafted + Σ withheld` holds over the set, and a class that
    withheld nothing reports no zero.
  - **Contestation is decided over every PVID at the key, before either dial runs.** A `--clin-sig` or
    `--min-confidence` applied first would remove the dissenting record and pick the winner exactly as
    the `mode()` this design already refused would; a test constructs a dissenter that either dial
    alone would have hidden. Where the records agree, one row is written and the record count, the
    PVIDs and the best stated confidence stay in the transcription.
  - **Identity is the whole coordinate or nothing**, since the snapshot has no rsID column at all — and
    the row still matches on the same five columns a ClinVar-drafted row does, so a coordinate both
    sources speak about is one row rather than two. No `clinvar`, `pathogenic` or `benign` is folded:
    all three are ClinVar flags by their own field descriptions, and a position appearing in ClinVar's
    gene map says nothing about whether *this allele* is in ClinVar. No `studies.csv` row is drafted —
    the ANNOVAR channel carries no PMID — and the run says so, because that table is mandatory. A
    position two requested genes both claim leaves `gene` **empty**, counted and named: a joined
    `BRCA1, BRCA2` is not a symbol `check-identifiers` resolves, and picking one is the gene model the
    pass went to ClinVar to avoid inventing.
  - **New: `pubmind` in `DRAFT_PROJECTIONS`**, projected onto `clin_sig`, so a module drafted from
    PubMind cannot confirm itself when the concordance check reads the same column (`@draft-digest`).
    Its `identity` is the coordinate and **not** the provider's `match_on`: the source states no
    rs-number, so an rs-number an author adds later is a change to the row's spelling, not to the call.
  - **Unknown terms warn and never gate, and the drafter does not call the acquisition gate.**
    `check_declared_use` decides whether a *fetch* may proceed and skips on unknown terms, which is
    right for a pass that would go and get such data. Nothing is fetched here — there is deliberately
    no `ensure_pubmind_snapshot`, the operator built the snapshot with our own command, and refusing to
    read it would make that command's output a file nothing may consume. The reason is reported in the
    source's own words instead, and the licence row the provider writes carries `None` on every term,
    which does not taint: `taints_commercial_use` requires an explicit `False`. That is § A's finding,
    re-asserted here over the row this provider actually writes rather than trusted from a fixture.
  - **New: `just-dna-enricher hint variant --pubmind-cache`** (§ D) — PubMind's records beside the cell
    an author is about to fill, **never filling it**: `clin_sig` is what the concordance check
    cross-examines, so a hint supplying it from one of the authorities being compared would make the
    check agree with the source it is checking (`@hint-redundancy-bearing`). Three states rather than
    two: no snapshot is *nobody asked* and names `$JUST_DNA_PUBMIND_CACHE`, a snapshot holding nothing
    at the allele is an absence in their corpus, and disagreeing records are all reported with none
    picked. It answers for a coordinate the caller typed as well as one an rsID resolved to, because
    their channel is coordinate-keyed and most of its rows carry no rs-number.
  - **A dial belonging to the other authority is named rather than ignored.** `--min-review-stars` and
    `--max-citations` under `--source pubmind`, and `--min-confidence` under `--source clinvar`, warn
    when set away from their default: a run that honoured neither the flag nor the author's
    expectation is the failure worth reporting before it happens.

- **RM132 — `pharm_variants.csv` can cite the evidence for its own claim.** *(`just-dna-format` +
  `just-dna-compiler` + `just-dna-enricher`; a new optional authored column, additive under Principles
  3 and 8, and no published module is invalidated.)*

  A ClinPGx-drafted module carried **1,482** drug-response rows and had nowhere to ground any of them:
  sixteen model fields, thirteen authored, none a PMID or DOI. `studies.csv` cannot close it, and that
  is structural rather than an oversight — a study row keys on `(variant_key, pmid)` and attaches to
  the **variant**, while a `pharm_variants.csv` row keys on
  `(variant_key, drug, genotype, phenotype_category, annotation_id)`, so one study row would attach
  the paper to every drug, genotype and phenotype category recorded for that variant at once.
  Widening `studies.csv`'s key was refused for the reason RM47 already refused it: it would make a
  study row's subject depend on which table read it. `evidence_level` is not the handle either — it
  points at somebody else's *grading of* the evidence rather than at the evidence — and the licence
  row's `source`/`dataset` state redistribution terms rather than grounding a claim.

  **`PharmVariantRow.pmid`**, optional and free-form under the one grammar `spec.validate_pmid_cell`
  owns, so an author who has met `StudyRow.pmid` or `MeasureBinRow.pmid` learns nothing new. That is
  why a full-cost authored column (P9) is taken here rather than deferred for demand: demand fixes an
  *unfixed* shape, and RM47 fixed this one a release ago for a structurally identical table.

  **`provenance_quote` does not follow, and the release says so rather than leaving it implied.** The
  row cites; `studies.csv` and `literature.csv` describe. That is the line that stops `StudyRow`'s
  whole provenance column set — population, `p_value_num`, `effect_size`, `provenance_quote`,
  `curator` — migrating onto a citing row one column at a time, and a body of clinical claims this
  size is exactly where the question gets asked next.

  **Both literature cross-check sites learned the site in this release**, which is RM47's recorded
  lesson in its own words: a column shipped without them would make every citation from it read as a
  stale orphan in one direction and be invisible in the other. `_cross_check_literature` (with
  `split_cited_literature` and `_check_quote_counter_is_current` beneath it) and the enricher's
  `enrich_literature` both read it, so a pharm-grounded citation is checked for existence and
  identifiers exactly like a study-grounded one — and a module whose only citations are pharm pointers
  is now enriched rather than refused.

  **The roster is derived, so there will not be a fourth round of this.** `_CITING_TABLE_KINDS` is
  every `_TABLE_KINDS` model declaring a `pmid`, and the new public
  `load_citing_rows` / `table_citations` walk it — the pair the enricher reads through, so a second
  copy of the table roster in that tier (the RM40/RM41 shape) is not repeated, and a test walks the
  enricher's own source with `ast` to assert none is kept. `load_binning_rows` / `binning_citations`
  stay and stay narrow: a caller asking for the binning kinds is asking about thresholds, not about
  the citations a module makes. The internal third parameter of `split_cited_literature` is renamed
  `bin_rows` → `kind_rows` to match what it always held.

  **One warning text moved, deliberately**: `literature_row_uncited` now reads *"no study, bin or
  pharm row in this module cites"*. The **code** is the stable handle and is unchanged; the phrase is
  pinned by the suite, which is what makes the rewording a deliberate act rather than a drift.

  Optionality is proved by running it rather than by citing `exclude_none`: a spec carrying no `pmid`
  header hashes to the same `content_signature` as the same spec carrying the header with every cell
  empty, and a filled cell moves it. The round trip is asserted on the `pharm_variants.parquet` bytes
  as well as on both identities.

## 2026-08-24 — twelve consumer items in one pass (S63–S74)

**Packages: `just-dna-format`, `just-dna-compiler`, `just-dna-enricher` — a MINOR, cut inside 0.7.0
(tagged `v0.7.0` on 2026-09-12); it was deliberately left uncut when written (2026-08-27).** The number is not decided, so nothing here names one: the replies'
markers read `next-minor` and every doc dates a change by its `Sn` rather than by a version that
does not exist yet. Answered is not installable, and here it is not even tagged.
Most of what follows is patch-class legibility, but three changes are each independently additive
and so size the release under P3: `VerificationRecord.producer`, `compilation.dropped_rows`, and
the new public `load_spec`. Legality sizes the release and severity only orders the queue inside
it, so a pass that is mostly warnings still cuts as a minor when one field is new. Two
reporters, twelve items, answered serially. Eight shipped code, four are filed; the counts below are
off the tree rather than remembered.

**Filed:** RM128 (`enrich()`'s lost work), RM130 (a conflict sidecar), RM131 (`warnings` structure),
RM132 (`pharm_variants.csv` citations), RM133 (an amendable card subtitle), plus the `stats` counter
retype queued to the 1.0 tracker.

**The two findings that cost real work:**

- **A sidecar writer that truncates in place leaves a valid short file, and a merge believes it
  (S66).** Nine writers across the enricher and format tiers used `open(path, "w")` + `csv.DictWriter`,
  so a killed process left a table that parses cleanly and is simply shorter. For `resolution.csv`
  that is the worst residue available: the next run reads it back, merges on `subject`, and believes
  it — and the three branches of `enrich()` that deliberately write **no row** for an unanswerable
  subject make "fewer rows" a state the table reaches honestly. The reported incident had a
  client-killed run keep going, reach the write, and replace a restored 330-row table with **162**
  rows, after which the module validated, closed and compiled green. Fixed with
  `layout.atomic_writer`/`atomic_write_text`. **Three writers were reported and nine were routed** —
  the guard walks the set with an AST check and asserts an equality, and was watched failing on
  pre-fix source first.
- **The better-resolved module was the loud one (S67).** `_verify_vrs_ids` emitted one warning per
  allele where `_vrs_coverage` aggregates the same fact, and which path an allele took was decided by
  whether the enricher happened to mint an id for it. Noise ran *inversely* to how well-resolved a
  module was: 80 of a 101-row module's 85 warnings, with the three findings its author could act on at
  positions 83–85, against a 57,595-row module producing one line. The governing rule was already in
  the file — *a finding no authored edit could clear is not a `strict` matter* — spent on severity
  alone.

**Also shipped:** field descriptions on the three `ModuleInfo` fields that had none, plus a guard
asserting every authored field across 28 models carries one (S63). `VerificationRecord.producer`, so
a merge stops restamping records it did not produce, with the document-level field's own description
corrected because it *was* the false claim (S71/RM129). The `panel:` deprecation gated on its
replacement existing and no longer claiming *"nothing else is lost"* — both halves, since gating alone
leaves the false clause standing (S69). A `detail` on the clin-sig record and a warning when any check
reports findings; nothing read `VerificationRecord.findings` at all (S70). `row_count`, `table_rows`
documented, and a composite-`gene` warning (S72). `compilation.dropped_rows`, closing the residue a
consumer's recomputation guard could not see (S65). Public `load_spec`, ending a private-symbol reach
the enricher itself was making (S74).

**Two answers are the deliverable and shipped no code.** S64 asked us to justify the attestation
binding or split it along `content_signature`'s line — the split is refused because that line excludes
**name, version and namespace**, so a binding drawn there makes a closure **transferable across a
rename**; and the route that actually unblocks the registry is registry-owned metadata
(`IDENTITY_AUTHORITY_KEYS`' shape), which means their endpoint was never gated on us. S73 asked which
provenance model `pharm_variants.csv` was meant to use, and the tree had answered it a release earlier
under a rule nobody had stated generally: **a row cites when its claim is finer-grained than
`studies.csv`' key.**

**A 26-finding dogfooding note had arrived in `ROADMAP.md` rather than the inbox**, where the ledger
cannot see it. Eight of its findings had `Sn` twins; the other eight are dispositioned in place — one
(D17) did not reproduce, one (D11) is our own documented policy, three went to the idea-book with the
cheap half separated from the design half, and one is cross-repo.

Suite 2881 → 2916 (+8 skipped), green throughout; `ruff check` clean.

## 2026-08-21 — the Constitution says rules only, and gained three (RM127 closed, RM126 → 0.7)

**Documentation only; no package changed.** [S62](CONSUMER_SUGGESTIONS_HISTORY.md)'s finding was that a
*corrected derivation* — an existing published field whose derivation changes, so the same spec yields
a different value — is in none of the three sizing rows, and that the safety argument used to clear it
(*`content_signature` is unchanged, measured*) is **incapable of failing**, because `stats` sits outside
the signature by design. A check that cannot fail read as a pass (`@tautology-zero`), one level up from
where RM123 caught the same shape the same week.

**Principle 3 gains two rules.** *Release class and artifact staleness are different axes* — a corrected
derivation is a bug fix, so it **may ship in any release**, since deferring it to a minor means
knowingly serving a wrong value meanwhile; what it may not do is ship **silently**. And *authored
identity is not the sizing test*, which disarms the clause that sized RM121.

**The charter is now rules only, by its own header item**, and came out **11.5% smaller (17,239 →
15,263 bytes) while gaining three rules.** Reasoning, evidence, open questions, superseded states and
rhetoric are banned from it, along with any outward reference beyond a published version a rule turns
on — the old phrasing said the file *"points to no other document"* as a description and `the 0.4.1
plan` drifted in anyway, so it is now an instruction. The four existing amendment entries moved
**verbatim** to the new [CONSTITUTION_AMENDMENTS_HISTORY.md](CONSTITUTION_AMENDMENTS_HISTORY.md), which
may cite `RMn` and consumer reports freely.

**Principle 9 exists because the audit caught a rule about to be deleted.** The cost-by-layer pricing —
parquet approximately free, derived CSV half, authored schema full — was stated *only* inside an
amendment entry, and is cited by CLAUDE.md's coding standards. Moving the amendments out wholesale
would have silently removed it, so it was promoted to a numbered principle instead.

**[RM127](ROADMAP_HISTORY.md#rm127--a-corrected-derivation-has-no-release-class-and-the-version-number-is-the-wrong-place-to-carry-one)
is closed** — filed, rewritten and answered inside one pass.
**[RM126](ROADMAP_HISTORY.md#rm126--nothing-tells-a-consumer-what-a-release-changed-about-compiled-output)
moves to 0.7 as owed rather than deferred**: the amendment obliges a release to declare its
corrections, and that channel does not exist yet, so the charter currently names a surface that is not
there. Two axes — `output_differs` measured by a previous-tag sweep, correction-versus-addition
declared — with a gate that fails a release whose measured change carries no declaration.

## 2026-08-21 — a patch changed a parquet schema, and nothing could say so (S62, RM126, RM127)

**Nothing shipped; two items filed.** A new consumer, **just-dna-registry**, adopted
`0.6.1 → 0.6.6` and ran the catalog sweep whose job is to find published artifacts that should be
recompiled. It correctly reported nothing to do, at all three layers, while `manifest.stats.genes` —
which feeds their gene facet — sat stale on every star-allele and copy-number module they publish.

**Measured, and wider than the report.** All sixteen `reference_examples/` compiled under `v0.6.1`
in a detached worktree and again under `0.6.6`, spec inputs byte-identical across the interval, which
is entirely patch releases: **16/16 changed a published manifest field, 10/16 moved `artifact.digest`,
0/16 moved `content_signature`.** The digest movement is `studies.parquet` +257 bytes on each of the
ten — **RM120's `curator` column, first present in `v0.6.5`.** So the *parquet schema* moved across a
patch interval, which the reporter had not seen; they reported changed manifest fields.

Authored identity held on all sixteen, which is the charter working: an unset optional column is
omitted from `content_signature`. **The sharpest number is the one that took a recount: six of the
sixteen changed a published, indexed manifest field with *both* hashes byte-identical** — `apoe_epsilon`
went `genes: []` → `["APOE"]` at the same `artifact.digest` and the same `content_signature`.
(`stats.genes` moved on seven modules; an earlier draft of this entry said eight.) That is precisely why nothing can see this — a digest comparison, a
signature comparison and `revalidate` are each correct to report no change while an indexed field goes
stale. **[RM126](ROADMAP_HISTORY.md#rm126--nothing-tells-a-consumer-what-a-release-changed-about-compiled-output)**
is the missing third axis, asked for as an interval-keyed declaration with the axes separated,
explicitly not a `should_rebuild` verdict, and with unknown-interval as a *state* rather than an empty
result. The guard it needs is a measurement rather than a hand-kept map, and the sweep above is its
prototype.

**[RM127](ROADMAP_HISTORY.md#rm127--a-corrected-derivation-has-no-release-class-and-the-version-number-is-the-wrong-place-to-carry-one) was filed and rewritten the same
day, and the withdrawal is the useful part.** It first read *the release table and the practice
disagree*, indicting `curator`'s patch. Withdrawn: `curator` is additive, no published module can carry
it, **no stored value became wrong**, so a patch is defensible and the table is merely strict. The
defect is RM121 alone, and its change class is not in the taxonomy — an existing published field whose
*derivation was corrected*. **Why it read as safe is the keeper:** the only test applied was *does
authored identity move*, and `stats` sits outside `content_signature` **by design**, so that test
cannot fail there. A tautology read as a pass (`@tautology-zero`), one level up from where RM123 caught
the same shape that week. The structural edge — a field outside identity is one nothing can see move,
so **the cheapest changes have no detection channel**: six of sixteen examples changed a published
indexed field with both hashes byte-identical. And since a corrected derivation is a **bug fix**,
deferring it to a minor means serving a wrong value meanwhile — so the release number cannot carry
staleness at all, and the two axes separate rather than reconcile.

**Not an instance, and separated deliberately:** RM106's warning de-duplication. The release table
already sizes a warning or a count as patch-level legibility, so `compilation.warnings` was never
promised stability across a patch. It is the argument *for* the reporter's axis decomposition — warning
text is patch-legal and a column is not, so one "did the output change" bit would have been useless.

**Scope of the negative:** the sweep is an offline compile over sixteen specs. Enricher-side outputs
were not compared across the interval, so `verification.json` and the documents RM123 touched are
unmeasured rather than unchanged.

## 2026-08-21 — the triage loop's threshold counter went blind for the second time

**Documentation only; no package changed.** The [triage loop](CONSUMER_TRIAGE_LOOP.md) § 4 counters
grep `ROADMAP.md` for open items to decide when to ask the user whether the next minor should start.
The 2026-08-21 decision round rewrote all four open items' status lines to lead with what had just
been decided, which pushed the release-class phrase out of the slot the grep reads and wrapped one of
them across a line. **The count read zero with four grounded items in the file** — the direction that
matters, because a zero reads as an all-clear.

This is the counter's **second** failure: the first counted a literal `**0.6**` and kept counting it
after 0.6 shipped, fixed by counting the idiom instead. The idiom then drifted. The durable half of
the repair is that the release-class token is now named as a **fixed field** in
[ROADMAP § Active items](ROADMAP.md#active-items) — verbatim, on one line, with everything else the
status wants to say after it — so the rule sits where a status line is *written* rather than only in
the file that reads it. The incident is in [CONSUMER_TRIAGE_LOOP § 6](CONSUMER_TRIAGE_LOOP.md#6-gotchas-found-while-building-this).
A phrase a tool greps is an API whether or not the tool belongs to a consumer (`@warning-text-is-api`).

Also: the CHANGELOG's `(latest)` marker had stayed on the second entry when the decision round
prepended a new one, against this file's own newest-first rule. Moved — **and then it went stale a
second time within the same pass**, when this entry was prepended above the one that had just been
corrected. That is twice in two prepends. The marker is a *derived* fact — "the topmost entry in a
newest-first file" — restated by hand, which is the exact pattern the RM104–RM111 batch named as the
thing worth carrying out of it, and the file's preamble already says *Newest first*. Surfaced rather
than acted on, because retiring a convention across every heading is a bigger call than this pass:
the next person to trip on it has the evidence to delete the marker outright.

## 2026-08-21 — just-dna-lite's consumer-side changes from the just-module-creator hand-off

**Consumer-side only; nothing in this repo changed.** Recorded because the working agreement asks
for cross-repo integration changes, and because the agents most affected are the hand-off's own
authors — they asked just-dna-lite for ~60 reads and this is what the first tranche did. Their
document lives at `just-dna-lite/docs/CONSUMER_HANDOFF_from_just-module-creator.md`; the reply, with
a verdict per item, is at `just-dna-lite/docs/reviews/consumer-handoff-triage.md`.

**A correction to what a consumer believed about the published corpus.** Both that repo's CLAUDE.md
and the hand-off assumed no module on HuggingFace publishes a `manifest.json` — CLAUDE.md said "every
module on HuggingFace today" and the hand-off called the logo fallback "dead code in production" on
the same premise. Measured 2026-08-21 against `just-dna-seq/annotators`: **all ten modules publish
one.** Attestation (INTEGRATION_0_6 § 2.8) is therefore the *normal* discovery path there and probing
is the exception. Checked for the failure that implies — a file present at the path but absent from
`artifact.files` is now dropped where it used to be probed and found — and the attested set matches
what is present on all ten, so no side table was lost.

**RM43's status was stale downstream by two releases.** just-dna-lite's docs still said the
`pharm_variants` coordinate fill "waits on RM43", and two comments in its annotation engine asserted
that the compiler applies `resolution.csv` to `weights.parquet` alone. Verified against installed
compiler 0.6.1 (`compiler.py:499`) and corrected. Consequence worth knowing if you maintain a similar
consumer: **classify a lead table by the values it holds, not by its family name.** Both generations
are live — that repo's shipped `pharmgkb` is a 0.5 artifact measuring 0 of 1482 rows placed, while a
0.6 recompile of the same spec qualifies for a position join — so a value probe routes both correctly
and no `positional_rows` gate is needed in the join path.

**A phase asymmetry that is a consumer bug, not a format one, and is now reported rather than
silent.** A VCF reader that sorts a genotype (as that repo's does) cannot match an authored genotype
held in homolog order, in either ordering. Sorting the *module* side is not the fix — it folds `A|G`
and `G|A` into one key and manufactures a match the module never stated — so the module side still
never sorts and the unmatchable rows are now counted and logged before normalization strips the `|`
that reveals them. Nothing here needs to change; noted so another consumer does not "fix" it by
sorting.

**Two consumer-side reads that now use this repo's own constants rather than restating them.**
`README_CANDIDATES` reached that repo's HuggingFace publisher allowlist, which had omitted it — so
`manifest.readme` attested a file the upload never sent, and `verify_manifest(check_readme=True)`
passed anyway because absent is not a failure there. And discovery now keeps `identity.version`,
`artifact.digest` and the `weighting` block from a remote manifest it was already fetching and
validating; before, every remotely discovered module reported no provenance at all. All three stay
tri-state.

**Filed separately in [ROADMAP.md](ROADMAP.md):** `manifest.stats.genes` is derived from
`variants.csv` alone, so a module whose gene is stated only in a PGx or binning table publishes
`gene_count: 0` and cannot be found by gene. Originally measured by just-module-creator; relayed
because neither consumer owns `variant_stats`.

---

**Older entries are in two archives, both cut at a release boundary rather than a date.** Entries that
shipped in a 0.6 number are in [CHANGELOG_0_6.md](history/CHANGELOG_0_6.md), split out on 2026-09-12 at
the `v0.6.6` tag — four entries dated 2026-08-21 shipped in 0.7.0 and stay above, which is why the cut
was read off `git show` and not off the dates. Entries dated 2026-08-11 and earlier — the whole 0.5
line and everything before it — are in [CHANGELOG_PRE_0_6.md](history/CHANGELOG_PRE_0_6.md). Neither
split is a change of format: each archive is this same document continued downward.
