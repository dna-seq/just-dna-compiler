# Decisions

The calls settled with the maintainer, one section each, `## Dn — the call (date)`, newest last: what
was decided, why, and the alternative it rejected. A call is never edited after the fact; a later one
that changes it says which it amends.

## D1 — strict accepts one variant under two rsIDs, with a warning (2026-12-08)

The person, on [desk #645](https://github.com/fogbank-isles/desk/issues/645): "1+warning from compiler". Strict
accepts an `ambiguous` row when every candidate rsID names one and the same variant (one VRS id) and the row was
authored by position. The row stays `ambiguous`, its label is the lowest-numbered rsID, and the compiler warns on it in
both modes. Candidates naming different variants still refuse. Why: two rsIDs for one variant are dbSNP's unmerged
duplicate, not a disagreement about the variant, and the identity the artifact keys on is the same either way. The
registry's strict upgrade of `pathogenic` (14 SURF1 rows) could not otherwise be re-derived without the author's
`overrides.csv`. Rejected: keep refusing (option 2), and a per-run sweep flag (option 3, one flag meaning different
things on different runs). Amends the rule in COMPILER.md, Resolution, that an rsID picked among equals never passes
strict. Built as RM502 part 4, on 0.11.

## D2 — the ClinVar drafter leaves a method-only citation out, and the compiler warns on a variant with no study (2026-12-12)

The person, on [desk #694](https://github.com/fogbank-isles/desk/issues/694): "1+ make compiler warn on missing studies".
Option 1: when the drafter builds `studies.csv` from ClinVar, a citation the record marks only as the submitter's
assertion method (ACMG 2015, a lab's own criteria paper) is left out, and the draft reports every variant left with no
study in one aggregated finding. The "+" is new: the compiler itself warns when a `variants.csv` variant has no
`studies.csv` row naming it, so an author who ignores the draft report is still told at compile time. Why: a method
paper was never evidence about the variant, so leaving it out loses no real grounding, and today grounding is checked
per table only (the file exists and holds a row), so a variant with no study compiles silently. Rejected: option 2, a
new optional `StudyRow` column marking the row as the source's method citation (an authored column, against the rule
to weight proposals toward fewer entities, and the row would still read as a citation to any reader ignoring the
column). The drafter half is RM495 step 3, built on 0.12 on this default; the compiler warning is placed in 0.13 by the
pm, its item filed by the lead.

## D3 — the lead publishes the fix releases of the three packages itself (2026-12-13)

The person, in the lead's session: "You now get a grant to auto-publish 'tac' bugfix versions to pypi, use
UV_PUBLISH_TOKEN from pypirc", then "For three packages (compiler, format, enricher)". The lead publishes, without
handing the step to the person, every patch release and every tac (odd, fix) minor of `just-dna-format`,
`just-dna-compiler` and `just-dna-enricher`, once the cut's gates are green; the token comes from `~/.pypirc` and
never enters a log or a transcript. Why: a fix release waited on the person's terminal for a step with no judgement
left in it (0.11.1 was never published while its patches waited). Rejected: the standing rule of 2026-11-03,
"pypi stays human gated", which this amends for fix releases only; a tic (even, feature) minor and a major stay the
person's. Amends the lead's grant in `docs/seats/LEAD.md`.

## D4 — an item that drops before a cut rides the release still uncut, the last train (2026-12-14)

The person, in the pm's chat, of RM542 (a module carrying a multi-SNP prediction model, IrisPlex, S198), which the
pm had placed in the even minor after 0.12: "The rule is that if something like this drops it gets into uncut one.
The last train thing". So a new item of this kind, a consumer's ask the pm sizes as a minor, goes into the release
that is not yet cut, here 0.12, not into the next minor of its class. RM542 moves into 0.12. Why: a consumer is
building on it now, and the next train is a release cycle away. Rejected: the pm's placement in the next even minor
with its shape decided at that minor's interview, and the desk question it raised
([desk #777](https://github.com/fogbank-isles/desk/issues/777)), whose options were that or parking. Amends, for
such items, the pm's 2026-11-15 reading of the smaller-minors rule ("no new table kind").

## D5 — anything keyed is normalized to one canonical shape before it is compared or hashed (2026-12-14)

The person, in the pm's chat, on the pm's remark that a coefficient inside `meta.csv`'s `members` cell would make
`0.5` and `0.50` two row keys: "It is a bug. Fix repo-wide. All such items are to be normalized before hashing and
afair we do that for other stuf like this. Add to repo memory in capsbold that Anything keyed is always normalized,
harmonized, deteministically sorted and brought to a canonical, absolute shape." Written into `CLAUDE.md`'s coding
standards. The pm then measured the shipped case: `meta.normalize_members` sorts members and conditions but keeps
each value as spelled, so `variants[genotype=G/A]` and `variants[genotype=A/G]`, and `rsid=RS123` and `rsid=rs123`,
are two `members_key`s today. The fix, and a sweep of every other key for the same defect, is the lead's, on `0.12`
under D4. Why: a key that two spellings of one value can split lets a duplicate through, and a digest over it is a
digest of the spelling. Rejected: keeping a key as authored and canonicalizing only at a later join.

**Not a charter matter** (the person, the same hour: "Do i relly need to add fucking tRIVIA to fucking constitutuion?
It's programmers abc on keying"). The class had fired per site at least seven times before (RM214, RM215, RM270,
RM273, RM363, RM375, RM454), each fixed where it fired. So the rule stays out of `CONSTITUTION.md`, and RM543 also
ships a CI test that walks every key field and asserts that two spellings of one value give one key.

## D6 — a key is built only from normalized types, and a static type check refuses anything else (2026-12-14)

The person, in the pm's chat, amending D5's means: "In code, make some middleware/decorator for anything that is
keyed upon and add I dunno, derivative types? Ie NormalizedFloat etc, if something goes intodecorator that is not of
Normalized class derivative, it's caugt statically, buld-time by linter, even pre-tests. Proper typing saves lives".
So every key and stamped identity is built through one keying layer (a decorator or a key builder) whose parameters
accept only normalized types (`NormalizedFloat`, a canonical genotype, a canonical rsID and so on), each constructed
only by its column's normalizer. A raw `str` or `float` passed to it is a type error, and a static type checker run
in CI before the tests refuses it. CI runs `ruff` only today, so the type-check gate is part of this. Why: D5 written
as a rule is still remembered rather than enforced, and the class fired seven times. Rejected: the runtime CI test
D5 named as the guard, which is kept but is no longer the primary gate, since it catches a missing normalizer only
for the spellings it tries. Amends D5. Built by the lead as part of RM543 on `0.12`.

## D7 — the code base is strictly typed and warning-free, and green by 0.13 (2026-12-14)

The person, in the pm's chat: "Add a type-check and make that type check strict and green by 0.13, so that there's no
'Any' imports, no Typehints missing in signatures and tbh this should've been in my core rules, I feel some erosion
took place while I was not looking into the code sternly. Might've been lost when I switched from Cursor, no
yelows/warnings was my shipment rule for code quality." So a strict static type check runs in CI before the tests,
over the three packages' `src` trees. `typing.Any` is banned (an explicit `Any`, an `Any` import, an `Any` return). Every
function signature is fully hinted. No lint warning and no runtime warning ships. It is green at the 0.13 cut, and
written into `CLAUDE.md` as the shipment rule. Measured by the pm the same hour (mypy `--strict`, no plugins, on
`main`): **1,724 errors in 161 of 211 files**, led by `arg-type` 579, `type-arg` 475, `dict-item` 137,
`attr-defined` 107, `call-arg` 104, `no-untyped-def` 70. Some of the `call-arg` and `arg-type` errors may be pydantic
constructors that the pydantic mypy plugin would clear, so that count is an upper bound. About 170 lines name `Any`.
The checker and its plugins are the lead's choice. D6's keying layer gets its strict gate in 0.12 on its own modules;
this widens the gate to everything for 0.13. Why: the person's standing rule for code quality had eroded unenforced.
Rejected: a warning-level or advisory check, and a baseline file that freezes today's errors. Both leave the yellows
in place.

## D8 — a model coefficient is a canonical double, never an exact decimal (2026-12-14)

The person, in the pm's chat, on RM542's default of an exact decimal store beside a derived float: "Fake fidelity.
Better round to machine-epsilon. Or you're to meet the infamous 0.99999999-fifteen-times float comarsion and
reproducibility hell". So a coefficient is parsed to its IEEE-754 double, and that double is its canonical value for
the key, the identity and `reverse`, which writes the shortest form that reads back to the same double. Digits past
double precision are dropped at parse, and that precision is the contract. Why: two representations of one number
(a decimal for identity, a float for arithmetic) can disagree. Every comparison then has to pick one, which is the
reproducibility trap this format's keys exist to avoid (D5). Rejected: the pm's exact canonical decimal with a
derived `Float64`.

## D9 — a duplicate that differs only in spelling warns until 1.0, then strict refuses it (2026-12-14)

The person, in the pm's chat, on the lead's fork for RM543 (normalizing a table's duplicate key makes two rows that
differ only in spelling one key): "on refusals - A, that's a contract. Warn on compiling such and warn that in 1.0
it will be compile denial in strict". So on tables new in 0.8 or later, such a duplicate is refused, as those tables'
keys already fold. On tables first seen before 0.8, it compiles with a warning in both modes. The warning's text says
that from 1.0 it is a compile refusal under `strict`. Hashing and lookups are canonical everywhere (D5, D6). Why:
Principle 3, existing modules keep validating within a major, deprecated in a minor and refused at the major.
Rejected: (B), refusing everywhere in 0.12, which needs a Principle 3 amendment and breaks published modules on
upgrade. The 1.0 refusal goes on the 1.0-cleanup tracker.

## D10 — a Catalog score is bound on its pgs.csv row; the enricher materializes it, authored rows override (2026-12-14)

The person, in the pm's chat, on RM542 and RM16's shape. The pm had offered the link from a local model to the PGS
Catalog score it comes from either on the model's outcome rows in `meta.csv` (`source_pgs_id`, `source_role`,
`source_digest`) or on `pgs.csv` (`model`, `scoring_digest`). The person: "Then, this decides, not taste preference",
since the second costs two columns fewer and needs no role. Against the pm's claim that an override-only model leaves
the module not self-contained: "I do not agree, enricher can convert pgs catalog item into model-like machined table.
And overrides can be authored lines". So:
- `pgs.csv` gains optional `model` (the local handle of this Catalog score) and `scoring_digest` (the pin of the
  Catalog scoring file, copied by the drafter). Rows sharing a `pgs_id` must agree on both.
- The enricher materializes the bound Catalog score as a derived, machine-written terms table, in `model_terms`'s
  shape. The module is self-contained after enrichment, as with `resolution.csv`.
- Authored `model_terms.csv` rows for a bound model are overrides on the derived table: a row replaces the
  coefficient at its key, a new key adds a term, coefficient 0 removes one. The enricher reports which authored rows
  equal the base (redundant) and which differ (alterations), so altered weights are spelled as derived facts.
- `score_references.csv` names its subject by `model` only (its `pgs_id` column dropped). A bound model takes
  `training_ancestry` and `match_rate_floor` from its `pgs.csv` row.
Why: the binding is a fact about the Catalog item, which `pgs.csv` already describes, and it costs two columns fewer
with one meaning. Rejected: the three-column link on `meta.csv` with a copy/override role. Amends RM542's RC shape
(D4, written under RM542 in ROADMAP.md).

## D11 — `phenotype` is a key part of a meta-conclusion where it is stated, and absent from the key where it is not (2026-12-14)

The person, in the pm's chat, on fork (a) of RM542's adversarial round 1: "That makes perfect sense semantically,
isn't it? Metaconclusion is unique to fenotype if all other items match. Different phenotypes are not duplicate.
extra key part - also makes sense, key when it is defined only, don't mandate it everywhere". So `phenotype` joins
`MetaRow`'s key. Two rows that agree on everything else and state different phenotypes are not duplicates. A row
that states none keys exactly as before, and wherever a key is shown or published the absent part is omitted, not
written as an empty fifth component. An empty phenotype is its own value, never a wildcard that collides with every
stated one (`@absent-is-not-different` does not apply). Why: a scored outcome is one class of a model, so the class
is part of what makes the row unique. Rejected: a separate uniqueness check on scored rows only, which kept meta's
key at four parts (Astra's repair for the published key gaining a fifth part).

## D12 — a score below full coverage is a labelled partial sum, never refused outright (2026-12-14)

The person, in the pm's chat, on fork (b) of RM542's adversarial round 1: "b - default". So an `identity` model whose
sample matches fewer than all of its terms, but at least the floor, yields the observed partial sum, labelled
partial. Every published reference (mean, sd, quantile) is withheld for it. Only an analytic reference recomputed over
the matched terms may be shown, labelled as one. A `multinomial_logit` model still needs every term (round 1,
item 1). Why: an array genotype almost never covers every term of a large score. Rejected: refusing any score below
full coverage.

## D13 — an rsID dbSNP retracted but Ensembl still places keeps its placement; the retraction is recorded drift that warns in both modes (2026-12-14)

The person, on [desk #709](https://github.com/fogbank-isles/desk/issues/709) (which wins when dbSNP calls an rsID
unsupported and Ensembl still places it): "A: 2 … We're offline first and 1 breaks reproducibility. Retraction is
data-drift, and online should warn about the fact, not only that, record such drift detection into machined files
(cache online findings with date), so that offline replays gain parity on warnings if previously were done online
(keep the reminders to nag authors about the problem, rescan them when online)". So:
- Ensembl's placement wins in both modes, and the module compiles.
- An online run that finds dbSNP's retraction warns, and records the finding with its date in a machine-written
  file.
- An offline run replays that record and gives the same warning, so a warning never depends on the mode once it has
  been seen online.
- The warning keeps reminding the author until they act, and the next online run rescans the recorded ids.
- The single-variant lookup answers the same way, so a project using both never gets two answers for one id (the
  cost option 2 named).
Why: offline-first reproducibility; a retraction is drift in a source, never a property that may split the modes.
Rejected: option 1 (dbSNP wins in both modes), the pm's default, which the lead had built on `0.12`; it made offline
compiles refuse. The pm's question said it blocked nothing; it gated the 0.12 release, which is how it should have
read.

## D14 — below full coverage a matched-terms reference is allowed; a bound model states whether it equals its Catalog base (2026-12-14)

The person, in the pm's chat, on the pm's fixes for the just-prs survey's blockers (b) and (c). On (b): "module is
declarative, it checks nothing, declaring is exactly the goal". On (c): "ok". So:
- (b), amends D12. Below full coverage, published references stay withheld. A reference the consumer recomputes
  over exactly the matched terms is allowed, whether analytic (HWE over those terms' frequencies) or empirical (the
  consumer's own panel scored over those terms). It is labelled with its basis and the coverage it was computed at.
  The module declares that rule in its consumer contract and checks nothing.
- (c) A bound model's manifest carries `catalog_identical` (true or false), derived from the enricher's
  classification of its overrides, and a fact signature of its effective terms. Where it is false, a consumer scores
  the module's effective terms and never its own Catalog download, and inherits no Catalog calibration.
  `scoring_digest` is defined as just-prs's `scoring_fingerprint`: a versioned SHA-256 over the sorted (chrom, pos,
  effect_allele, weight, other_allele) rows, which survives recompression. Its version is pinned in the value.
Why: the just-prs consumer survey (pm/surveys, prs/) found D12 stricter than any consumer needs, and a bound model
that a consumer holding only the `pgs_id` would score as the unaltered Catalog file. Rejected: D12 as written, and
a `scoring_digest` over the downloaded file's bytes, which just-prs deletes after conversion.

## D15 — one coverage floor by matched weight; `pgs.csv.match_rate_floor` is deprecated in 0.12 and removed at 1.0 (2026-12-14)

The person, in the pm's chat, on blocker (a) of the just-prs consumer survey (a floor counting terms, where just-prs
deliberately measures weight-mass coverage), asked whether `match_rate_floor` goes away in 1.0; on the pm's answer:
"Yes, all set". So in 0.12, `weight_coverage_floor`, the share of a score's total absolute weight that the sample
matched, is added to `meta.csv` (custom models) and to `pgs.csv` (Catalog scores). `pgs.csv`'s count-based
`match_rate_floor` (since 0.4) is deprecated in the same release: a warning only, its behaviour unchanged. Where both
are set, the weight-based floor applies and the warning names the old column. It is removed at 1.0, with the
mechanical migration in that major's upgrade notes, and goes on the 1.0-cleanup tracker. Why: one concept, one name,
one basis across every score; Principle 3's two-step retirement, with the replacement present so the warning can be
acted on. Rejected: two floors on two bases kept side by side indefinitely.

## D16 — a bound Catalog score is pinned by the format's own logical fingerprint, `jdf1:<hex>`, checked from 0.12 (2026-12-15)

The person, on desk [#788](https://github.com/fogbank-isles/desk/issues/788), answered "A: 1": the format defines its
own logical fingerprint over a bound score's terms as the enricher materializes them, written `jdf1:<hex>` (the
prefix names the algorithm), and the enricher recomputes it on every re-download and reports verified, mismatch or
could-not-check. **Amends D14**, which had named just-prs's `scoring_fingerprint` as the function. Why: the lead found
that function has no production caller in just-prs, which records a hash of the file's name and bytes in a column of
that name, so an author copying just-prs's value would pass our check and mismatch forever; using the function
itself meant importing just-prs into the network tier (conflicting pins, five heavy packages) or copying private code
that drifts. Rejected: keeping D14 literally and waiting for just-prs to publish its logical fingerprint, which ships
0.12's pin unchecked. The prefix leaves room to accept just-prs's fingerprint later as a second, named algorithm, an
addition; aligning the two goes to just-prs as an upstream note.

## D17 — 0.12 ships an eye-colour reference example built with 0.12's own tooling (2026-12-15)

The person, in the pm's chat, answering desk [#790](https://github.com/fogbank-isles/desk/issues/790): "we would need
eye-color module reference example implemented using tooling of 0.12. It is half-planned in the model_terms design
round already. Compilation of it would be a good test". So RM542's examples gain an eye-colour module (IrisPlex's
six-SNP, three-class multinomial model, Walsh et al. 2011) authored through the 0.12 surfaces (`model_terms.csv`,
`meta.csv`'s model members) and compiled as the cut's test, beside the PGS002262 pair the default had chosen. Why: the
multinomial link is the shape no other real example exercises, and a real compile of it tests the release before it
ships. The pm reads this as before the cut (a test of the release) and as desk #790's option 1: the lead takes the
published coefficients from open-access reprints that agree to the digit and checks each counted allele against the
forward strand; if a safety filter stops that run, the numbers come from just-dna-curation with their source table
(option 3). Rejected: the default, IrisPlex left unbuilt in 0.12 with only made-up multinomial fixtures.

## D18 — 0.12's eye-colour example is HIrisPlex's three models from Walsh 2014's supplement; the skin model cannot be carried (2026-12-15)

The person gave the pm the HIrisPlex-S papers (`~/Documents/HirisPlexS/`) and said: "make the module from
HirisplexS (skin, eyes, hair)". Two findings decided its shape, so this records what 0.12 ships and why the third
model is absent. **Eye, hair and hair shade:** the parameters are published in full in Walsh 2014's Supplementary
Table 3 (PMID 24528593, the authors' own Excel tool, served openly by Elsevier's CDN), an intercept and a
coefficient per variant per class for all three models. They are authored as three `model_terms.csv` models with
`link=multinomial_logit` and checked by reproducing the authors' own published predictions. **Skin:** Walsh 2017
(PMID 28500464, CC BY) publishes the 36 variants' beta coefficients per class but no intercepts, saying only that
"the α and β for each SNP were derived from the full set of 1423 individuals"; the webtool computes skin
server-side and publishes nothing. Without the five intercepts the equations cannot be evaluated, and a module may
not invent them. So the skin half is not carried in 0.12, and the gap is filed for the pm to pursue with the
authors. Rejected: fitting the missing intercepts to the webtool's answers, which would publish numbers no paper
states and which the tool's manual reserves. This fulfils D17: the example is compiled before the cut.

## D19 — the gene-expression lookup is a new lane from GTEx release 8, not a wider Open Targets lane (2026-12-15)

The person, on desk [#816](https://github.com/fogbank-isles/desk/issues/816): "A: 2", with a link to
[GTEx's data licence page](https://gtexportal.org/home/license). So RM555 builds a lane from GTEx v8's own files: the
significant variant–gene pairs per tissue, and the files that rebuild which variants GTEx tested in each tissue. Why:
the consumer has to tell "tested, moves no gene" from "nobody tested it", and only GTEx v8's open files can say it (of
the 171 Longevity Map variants: 97 with an effect, 36 tested with none, 38 untested). Rejected: widening the
`opentargets` lane, which finds 73 of them and can never say "tested, no effect"; and GTEx v10, whose open files do not
rebuild the tested set. What comes with it, read off that licence page by the probe (`docs/probes/RM555_EQTL_LANES.md`,
b.1): the lane carries GTEx's acknowledgement sentence and a plain notice that release 8 is not the most current data,
which GTEx asks of anyone who redistributes an older release; the page names no standard licence and says nothing of
commercial use, so that stays unknown, which warns and never gates.

## D20 — the liaison and triage seats become one correspondence seat (2026-12-16)

The person, to the kit's seat-builder: "same corr moves on triage+liaison for -registry and -compiler (make sure to keep
repo-specific seat instructions and notes during these merges)", after the same merge in just-vcf the night before (the
kit's D318); then "yes", in the liaison's own session, to the rename, the union of the two grants, and the table. So
`just-dna-compiler/liaison` was renamed `just-dna-compiler/correspondence` and took the triage seat's work beside its own,
by the kit's `correspondence` role in its library shape: the consumers' inbox down, the upstreams up, in one context.
Both primings' texts moved whole into `docs/seats/CORRESPONDENCE.md`; the triage seat handed its duties over item by item
(its checklist heads `docs/seats/TRIAGE_NOTES.md`, which stays as its record) and retired. Why: a consumer's report whose
cause is upstream was a hand-off between two seats and is now one call; one account and one session read the chat
instead of two. Rejected: keeping the two seats side by side, as since 2026-11-03.

## D21 — the HIrisPlex-S skin model is dropped; Hart et al. 2013's rule-based predictor is formalized instead (2026-12-19)

The person, in the lead's session, after reading the published skin-colour models: "Drop skin. No open Fitzpatrick
model exists." and "2013 Hart, Croat Med J 8-plex — last model update. This is the only open model, rules based.
Formalize that instead." So RM567 closes, not shipped, superseded by RM587, and the letter asking the HIrisPlex-S authors
for their parameter table (desk #841) is no longer needed. Why: the HIrisPlex-S skin model's paper prints no intercepts
and its classes are fitted one against the rest, so it cannot be evaluated from anything published, and none of the other
models they read (BR-FDP-SKIN, VISAGE) publishes its parameters openly either. Hart et al. 2013 (PMID 23771755, CC BY) is a
decision tree over eight SNPs with nothing left unpublished. Rejected: waiting on the authors' answer (RM567's gate), and
fitting parameters to the HIrisPlex webtool's answers, which RM567 had already refused. The eye, hair and shade models of
the `hirisplex` reference example stay as they are.

## D22 — built fixes drop into a cut feature release that is still waiting on its publish, on the person's request (2026-12-20)

The person, in the lead's session, asked which fixes planned for 0.13 were already built while 0.12.0 waited on its
publish (desk #846, filed 2026-12-16), and then said: "Move the built fixes to 0.12 release, notify me once 0.12 is
rebuilt I'll publish. We shall do as so from now on on-request: built fixes drop into feature release if there was a lag
between cut and me areaching publication lever." So 0.12.0 is re-cut. It takes the fixes merged into `0.13` and the patch
branches held for the first patch after 0.12. The lead then names the new cut commit on the desk question. From now on, when a cut
feature (tic) minor has waited for its publish, the fixes built in the meantime move into it whenever the person asks,
and only then: the rule fires on their request, never by itself. It amends the lead's hold, kept in its notes since
2026-12-16, that no package source lands on `main` before the index shows the cut. Why: the fixes were finished and accepted, and
holding them for a patch and a fix minor after the publish only delayed them, with the 0.12 cut still unpublished. Rejected: publishing 0.12.0 as cut and shipping the
held fixes as the first patch and 0.13, the plan since 2026-12-16.

## D23 — the GWAS Catalog's bulk downloads become an offline lane, with gene and trait queries and summary statistics, in 0.14 (2026-12-20)

The person, in the pm's session, after the pm said the `gwas` pass reads only the Catalog's REST API, one rsID at a
time, and that nothing used the downloads page (https://www.ebi.ac.uk/gwas/docs/file-downloads): "Download it, compare
to api responses, goes as gwas offline for our enricher. Add the features you suggested too (whole genes/traits +
sumstats). Goes into 0.14 feature release on top of what you size (or already sized) there". So the pm probes the
downloads against what the API answers for the same variants, and three things join 0.14's scope (the even minor after
0.12) beside what is already there: an offline GWAS Catalog lane the `gwas` pass reads, so `--offline` answers from a
stated release where today nobody is asked; a query by gene or by trait, not only by the variants a module already
names; and the harmonised summary statistics. Their shapes come from the probe and go to 0.14's interview with the pm's
defaults. Why: the pass has no offline mode, and the bulk files are the Catalog's own published form of the same
associations. Rejected: keeping the REST API as the only route.

## D24 — a fix (tac) minor cuts only after the three consumers have integrated the latest feature minor and their minor-sized bugs are built into it (2026-12-20)

The person, in the pm's session: "New rule, -tac releases come out after -registry -creator and -lite all integrate the
latest feature release and submit the minor-sized bugs that pop up during. (it cuts after these fixes are built into it)".
So an odd minor's cut has a gate it did not have: just-dna-registry, just-module-creator and just-dna-lite have each
integrated the latest even (tic) minor, and each minor-sized defect they reported while integrating it is built into
the odd minor. A patch-sized one they report still ships as a patch on `main`, and the patch does not wait for this
gate. The 10–20 decided-items trigger still decides when a fix minor **starts**. This gate decides only when it may
**cut**. It applies from 0.13, which waits on the three consumers' integration of 0.12.0. Why: a fix minor exists to
carry the fixes that a feature minor's adoption turns up, and the three consumers are where that adoption happens.
Cutting before them ships a fix minor without the fixes it is for. Rejected: cutting a fix minor when its own scope is
built, whatever the consumers had reached (the practice until now).

## D25 — the consumers' preview runs beside the release round, not as a step of it; their bugs go through the pm's triage until the cut (2026-12-21)

The person, in the pm's session: "On previews: Correspondence is to communicate integration doces to upstream before
cut when the doc is built and all planned features are merged, before audits rounds, fixes, etc. Upon release, again,
name and communicate if there is changes since preview. Also take feedback and fix minor-sided bugs uncovered within
release before cut. Free audit basically + time saving item. In the release round process, place intergration +
preview not as separate round, but as asynchronous: integration doc is to be ready by the moment the last feature
merge lands from the plan, downstream bugs are to be taken in until cut. Same as with audit-found bugs, they go thu
your triage first and you decide if they're blocking and hold the cut, or wheter they go into -tac release. For -tac
releases the whole process is normally skipped, unless the release holds features of bugfixes needs something moved
downstream. You judge and decide by the pre-audit stage."

So, in a feature (tic) minor:

- **The release's INTEGRATION file is written by the time the last planned feature merges**, not at the cut. It is
  the lead's, as before; only its deadline moves.
- **The correspondence seat sends it to the three consumers** (just-dna-registry, just-module-creator, just-dna-lite)
  the moment it is ready, before the first review round, and the preview runs from then until the cut, beside the
  review rounds and their fixes, never as a round the cycle waits on.
- **What a consumer reports is taken in until the cut** and goes through the pm's triage exactly as a review's class
  does: the pm places it as *blocks the cut* (fixed in the release before it is cut) or as the next fix (tac) minor's,
  where D24's gate then holds that minor until it is built. A defect that is already in a published version, rather
  than in the release under preview, is placed as any other report: a patch on `main` where it is patch-sized.
- **At the release, correspondence tells the consumers what changed since the preview**, named item by item, or says
  that nothing did.

In a fix (tac) minor the preview is normally skipped. The pm decides, by the stage before the first review round,
whether this one needs it: it does when the minor carries a feature or a fix that makes a consumer move something.

Beside D24: D24 gates a fix minor's cut on the consumers' integration of the latest *published* feature minor; D25 is
their reading of a feature minor *before* it is published. A report from either goes through the same triage.

Why, in the person's words: "Free audit basically + time saving item". The consumers' integration is an audit on real
use, and running it beside the review rounds costs the cycle no time. Rejected: the preview as its own step that the
cycle waits on before the first review round (RELEASE_CYCLE § Minors, step 6, by the 2026-11-26 parity rule, which no
`Dn` records), and an INTEGRATION file whose deadline was the cut.

## D26 — `meta.csv` gains rule order and a count, as optional columns; no rules table (2026-12-22)

The person, in the pm's session, on [desk #910](https://github.com/fogbank-isles/desk/issues/910), quoting the pm's question
"Should I record option 1 plus min_count as your decision for 0.14 and close #910 with it?": "Yes, and proceed to
building detailed proposal". Their test for the choice: "The key to the decision here lies in reference. If something
other than models shall benefit from rules and may reference rules strings, then opt 2 makes sense. If it is tigthly
coupled to models, then columns."

So 0.14 adds optional columns to `meta.csv`: a name for the rule set a row belongs to, a rank inside it, the outcome when
no rule fired, and `min_count`, how many of the rows its members match must hold. The columns' spelling, semantics and
artifact shape are the proposal's ([proposals/PROPOSAL_0_14.md](proposals/PROPOSAL_0_14.md)). Why: by the person's test,
nothing outside `meta.csv` references a rule today. The one candidate found is a scored interaction term in
`model_terms.csv`, which nobody has asked for. Rejected: a rules table (a new table kind at full authored cost with one
referencing table), and a `COUNT(…)` operator in the member grammar (every consumer's parser grows). Not decided here: a
phase condition ("in trans"), which the proposal puts as a question.

## D27 — `pathogenic` and `benign` repeat the row's clinical call, whoever made it (2026-12-23)

The person, on [desk #939](https://github.com/fogbank-isles/desk/issues/939): "A: 1", and "Record what sources may set
the column in docs". Option 1: the two flags mirror the row's `clin_sig`, whichever source it came from. Their
descriptions stop saying "ClinVar", every drafter fills them by the one rule `upgraded()` uses, and the docs name the
sources that may set them. Why: published modules already behave this way under the upgrade step, and a separate column
still says whether the variant is in ClinVar. Rejected: ClinVar's call only, which would change the "needs an upgrade"
mark on modules already published. Built in 0.13 as RM640 with RM641; the list of sources joins it there.

## D28 — 0.14 is built now, beside 0.13 (2026-12-23)

The person, in the pm's session: "If 0.14 is planned, build it, I have holiday x2 quota to spend". So 0.14's branch opens
from 0.13's before 0.13 is cut, and its items are built while 0.13 goes through its review rounds. The items an interview
was to settle are built on the pm's defaults, written as the pm's in
[PROPOSAL_0_14 § 10](proposals/PROPOSAL_0_14.md). This is one release's departure from RELEASE_CYCLE's order
(§ Minors, an interview before the branch), not a new rule. Rejected: waiting for 0.13's cut and an interview sitting,
the usual order, which would leave the quota unspent.

## D29 — 0.14's `meta.csv` rules gain a `phase` column, whose one value is `trans` (2026-12-23)

The person, in the pm's session, on [desk #940](https://github.com/fogbank-isles/desk/issues/940): "On 940 - yes, 1". So a
rule can say that two hits sit on different copies of a gene, beside D26's columns. Why: it is what recessive disease
turns on, and "unknown" is an honest answer where a file has no phase. Rejected: counting only, which leaves every "two
variants" finding at "possibly both copies". How a consumer reads it is [probes/VCF_PHASING.md](probes/VCF_PHASING.md).

## D30 — 0.13 and 0.14 go straight through to their cuts, with the process's waits skipped (2026-12-23)

The person, in the pm's session: "you can build 0.13 and 0.14 in parallel, just merge 0.14 branches on top of 0.13 cut as
it arrives. As I said, a lot of quota, so push forward until 0.14 is cut, icluding 0.13 release. For all pacing and delays
we have in process - skip them, the reset is available until 25 dec so no downtime". Read by the pm as: no batching, no
quiet windows, no wait for a consumer to answer a preview, for these two minors. The checks stay (acceptance, reviews, the
sweep, CI, the lane gates), and publishing 0.14 stays the person's, as an even minor. Amends D28 in that 0.14 lands on 0.13's
cut. Rejected: the usual pacing, which would leave the quota unspent.

## D31 — 0.14 names the species and the build, and every module before it is human (2026-12-23)

The person, in the pm's session: "Anton wants to add pets to -lite, which is a significant change. Just-vcf now supports
37-38-t2t for humans, but non-human species were not planned initially. Basically: we need to explicitly name species and
ref/build now. Can we squeeze it into 0.14? All pre 0.14 modules are considered homo-sapiens w/o exception". So 0.14 takes
non-human modules, and a module compiled before it reads as human whatever its build says. This amends the pm's reading in
RM652, where a module with an unknown build and no species stayed unknown.

How it is built is the pm's: RM652 as amended, RM666 (a module may use its own species' chromosomes) and RM667 (the
enricher refuses to write human facts into another species' module), all in 0.14. From 0.14 a spec that leaves out either
key is warned, not refused. Rejected: refusing it now, which would invalidate every spec that validates today (Principles 3
and 8; it can come at 1.0); and the field alone, since a dog module could then not name chromosome 30 and would be given
human gene scores. Not promised: looking up a non-human variant or position, which is RM15.

## D32 — 0.14 is published by the seats, once its cut and audit pass (2026-12-24)

The person, in the pm's session: "you have a grant to publish 0.14 as soon as 0.14 cut+audit passes". So 0.14.0 goes to PyPI
without a further word from them. The lead publishes, as it does the fix releases (D3); the pm says when the audit has
passed. Read by the pm as: both review rounds over the whole 0.14 branch done, every class placed as blocking fixed, and
acceptance, the sweep, CI and the publish gates green on the merged cut. A red check or an open blocking class holds the
publish. This is for 0.14 only: later even minors stay the person's to publish. Amends D30's last clause. Rejected: waiting
for the person at the cut, the usual rule for an even minor.

## D33 — an odd (fix) minor may move the contract; consumers pin one minor at a time (2026-12-24)

The person, on [desk #972](https://github.com/fogbank-isles/desk/issues/972): "A: 2"; and, as just-module-creator's
liaison relays their words: "clamping should be as it were. Between two minors." So an odd minor may add a field to a strictly read model
or a member to a closed list (warning codes included), as D24 sends minor-sized fixes to it, and a consumer pins one
minor at a time; the registry keeps refusing a client one minor away. Why: D24's fix minor exists to carry exactly such
surface changes, and the window at each minor where registry and clients refuse each other until both move is the
accepted cost. Asked by S258 (just-module-creator's lead); just-dna-registry withdrew its matching S47. Rejected: odd
minors contract-stable with a CI check against the even tag (option 1, moving D24's fixes a release later), and even
readers taught to tolerate the next odd minor's optional fields and members (option 3, the seat's recommendation; a
feature of its own, and readers lose the strict guard against a misspelled field).

## D34 — 0.14's consumers get an early preview page now, before the last planned merge (2026-12-24)

The person, in the pm's session: "I assume rm673 doesn't change integration path much, so it's a good time to give all
concerned parties below (-registry -creator -lite) a doc to build preview branches." So `docs/PREVIEW_0_14.md`
goes to the three by the correspondence seat today, naming what is on the `0.14` branch, what is built and in review, and
what is not built, each with the commit to install. Reports go through the pm's triage until the cut, as D25 says.

It amends D25 for 0.14 only: the preview opens before the last planned feature merges. The INTEGRATION file keeps its
deadline and is sent then as the complete note, and the page is removed at the cut. Why: the three meet the species
change (D31) whatever else lands, and it is theirs to build for. Rejected: waiting for the last merge, which holds the
consumers' work behind items they do not touch.

## D35 — the correspondence seat replies to outside contributors in the person's standing, by a desk draft that posts on silence (2026-12-24)

The person, in the correspondence seat's session, answering [desk #957](https://github.com/fogbank-isles/desk/issues/957):
"get a grant to reply in my standing to external contributors. Pattern: draft in desk item with next day 3:00 deadline,
default = post as is". So a reply on this repository's own GitHub issues to someone who reported there is drafted whole
in a desk item with a deadline of the next day at 03:00 CET, and on silence the seat posts it as drafted, under the
person's GitHub account, signed as the seat. Why: replies restate what the inbox already committed, and a reporter
should not wait on a desk round trip, while the person keeps a window to edit or stop each one. Rejected: posting freely
with no draft (#957's option 1), asking for each reply with nothing posted on silence (option 2), and posting nothing on
GitHub (option 3, #957's old default). A new issue the seat files in another repository is not covered: it still waits
for the person's word.

## D36 — 0.14's branches merge untested, then one full suite over the whole (2026-12-24)

The person, in the pm's session, on hearing that the one-at-a-time acceptance queue is most of what holds 0.14: "we need
to drop testing after each branch. Merge all, no tests -> then full suite + fixes of the problems found." So every built
0.14 branch merges into `0.14` at once, with no acceptance and no touched-test run of its own; one full suite and
acceptance then runs over the merged branch, and what it finds is fixed there. As the pm reads it, an item still to be
built lands the same way and is covered by the next full run.

It is for 0.14 only. What stands before the publish does not move (D32): two review rounds over the whole branch, and a
green acceptance, sweep, CI and publish gates on the merged cut. Cost, accepted: until the first full run is green the
tip of `0.14` is untested, and a red is harder to trace to its branch. Rejected: one acceptance per branch (1.5 to 2
hours each, most red the first time), and the pm's proposal of the same hour, two batches after the species branches.

## D37 — 0.14 keeps its seven unbuilt features, each with a written design (2026-12-24)

The person, in the pm's session, answering [desk #999](https://github.com/fogbank-isles/desk/issues/999): "make a proposal for all unbuilt features into 0.14". So
RM607, RM608, RM609's pass, RM555, RM669, RM266 and RM378 stay in 0.14, and their designs are
[PROPOSAL_0_14_PT2](proposals/PROPOSAL_0_14_PT2.md). Why: they asked for these features in 0.14 (D19, D23), and authors can already write
non-human modules on the preview. Cost, accepted: 0.14 waits for them to be built and reviewed. Rejected: moving the seven to
0.16 and publishing a few days sooner. Items already sized into 0.15 or 0.16 are not touched.

## D38 — animal annotation databases are not built here; this repository wraps ones that exist (2026-12-24)

The person, in the pm's session, on just-dna-lite's ask for species-specific sources (RM683): "Building databases is outside of
scope of this repo, it belongs to prepare-annotations or something. We can wrap existing DBs if they name it, or parquets like
the Ensembl one once they're built." So an enricher pass serves another species by asking a database that already
answers, or by reading a parquet another repository built and published. On asking Ensembl for all five species (RM683 part 1), the same
evening: "Yes, this we can and should do via API until parquets exist for cats and dogs." Why: the enricher consumes reference data, and the human Ensembl
snapshot already works this way. Rejected: a builder here for each animal source (OMIA, EVA's bulk files, MGI, Animal QTLdb).

As the pm reads it, this is about the animal sources. The lanes already built here, and the two the person put in 0.14 by
name (GTEx, D19; the GWAS Catalog, D23), are not moved by it.

## D39 — 0.14 ships early: strict triage, and bug fixing goes to 0.15 (2026-12-24)

The person, in the pm's session: "expedite 0.14, be picky on triage, offload bugfixing to 0.15 in favor of early 0.14 release".
As the pm applies it:

- **What still holds the cut**, from a review or a consumer's preview: a normal run that gives a wrong answer without saying
  so, loses an author's data or crashes; a valid 0.13 module that 0.14 refuses or that no longer round-trips; a published name, column or code
  that is wrong and could not be changed after the release; a leaked secret or a breach of a source's terms. Everything else is a known issue with
  its item in 0.15.
- **One review round** over the whole branch. A second runs only if a blocker's fix changes a public surface. Otherwise a
  blocker's fix is checked by its own tests and the lead's read.
- **Scope is closed.** What is merged or staged on `build/014-fix2` ships. RM687 and RM688, not started, move to 0.15.
- **Not relaxed:** a green full suite, the sweep, CI and the publish gates (D7, D32).

Why: the consumers' species and offline work waits on this release. Cost, accepted: 0.14 ships with more known issues than 0.13 did, and
0.15 starts larger. Amends D36, which kept two rounds, and for these two items the pm's use of D4. Rejected: moving features that are already
built, which RELEASE_CYCLE forbids.

## D40 — a short batch of earlier failures runs before each full suite of 0.14 (2026-12-25)

The person, in the pm's session: "before full, first run flaky batch". As the pm reads it: before full run 3, and any later full run on
`0.14`, the test files that failed in the earlier full runs, plus any known to be flaky, run first on the merged tip. The full run
starts once that batch is green. Why: a full run takes over an hour, and a failure already known is found in minutes. The batch replaces nothing: the full
suite still has to be green before the cut (D36, D39). Rejected: going straight into run 3.

## D41 — the lead uploads refreshed copies of every published reference dataset on the pm's sign-off (2026-12-25)

The person, on the desk's #1316, choosing option 1 of two: "1". So the lead rebuilds and uploads a refreshed copy of any
reference dataset already published on Hugging Face once the pm has signed off in writing (the lane, the release label,
a dry run's file count, the reason), as RELEASE_CYCLE.md has said since the maintainer's 2026-11-07 rule ("you have HF
upload rights on PM's signoff (basically, two-agent consensus instead of human)"). Why: the lead's grant as written on
2026-12-24 named only the two new datasets (gtex_eqtl, gwas_catalog) and left every other dataset the person's, so four
published copies (clinvar, strchive, clinvar_gkm, civic) stood behind their sources with no one able to refresh them; the
two records disagreed. Deleting a published dataset or rewriting its history stays the person's, as do a new dataset and
a module upload to the registry. Rejected: option 2, each refresh's upload waiting for the person's yes on the desk.

## D42 — a module may carry a detector's reference panel; the detecting code never joins it (2026-12-27)

The person, in the pm's session, answering desk [#1383](https://github.com/fogbank-isles/desk/issues/1383)'s
item 1: "Yes, B. Plus in just-vcf we have a population detector. Also makes sense to have it inside modules
maybe? Same duplication problem, haveing same panels logic in two places is excessive"

**Decided:** 0.16's ancestry work is option B of the two the pm put to them — a module carries the
**reference panel** an ancestry detector reads (per-population marker frequencies), so the panel gains a
module's versioning, licence record, signature and registry entry, and just-vcf and just-dna-lite read ours
instead of each keeping their own copy. Option A, carrying only finer gnomAD population frequencies as notes
on findings, is rejected: the pm found no tracked code in just-dna-lite, just-dna-registry, just-prs or
just-vcf reading `frequencies.parquet` or `FrequencyRow` today, so finer notes would have had no reader.

**The second half is refused by the charter, and the pm says so rather than asking:** a module may carry the
panel, the method's name and its parameters, which are data; it may not carry the detecting code. Principle 1
is "declarative, never code" and the non-goal is "Not a runtime" — a consumer must be able to read a module
without executing anything the module ships. The duplication the person names is real but is **panel
storage**, not method: the three sibling code bases are not copies (just-dna-lite's fine model imports
just-vcf's projection; its mixture and European models are methods just-vcf does not have). Whether
just-dna-lite's models move into just-vcf is for those repositories, through correspondence, on the person's
word.

**Why:** "either we take it, and they then use ours" (the maintainer, ~22:00 CET the same day) is answered by
owning the reference data, not by duplicating the detection. **Cost, accepted:** this repository becomes the
owner of reference data its consumers now hold as local files, including its refreshes.

**Not decided here:** nothing is filed as a plan item until the pm's trial reports — whether a module may hold
a frequency table with no `variants.csv`, and whether `FrequencyRow`'s AC/AN can hold a panel that publishes
frequencies alone. If the latter fails, the item is a table kind of its own rather than the earlier default's
key widening. Desk #1383's items 2, 3 and 4 stay open.

## D43 — a module may carry published reference people; "sample" means what is being annotated (2026-12-29)

The person, answering desk [#1402](https://github.com/fogbank-isles/desk/issues/1402) with its option 1: "Cohort data
(frequencies), group data, can be a part of annotation data. Reference people... well, as long as it is reference. Sample
is what's being annotated."

**Decided:** a module may carry a table of published reference people, in a table of its own: a sample ID, the population and
the position on the axes, no genotypes. So RM762, the PCA half of the ancestry panels, is in 0.16 as one item. It completes
[D42](#d42--a-module-may-carry-a-detectors-reference-panel-the-detecting-code-never-joins-it-2026-12-27).

**The line it draws:** "no sample data" means nothing about the genome being annotated. Data about a cohort, a group or a
reference person is annotation, as long as it is reference. A later request for per-person data is read against that line.

**Why:** the spread inside a group is what tells whether a genome belongs to it or is only closest to it, and group averages
lose that.

**Rejected:** the variant tables alone (the question's default), which leaves just-vcf shipping the people's half itself, so
the two halves can drift apart. **Cost, accepted:** the format carries per-person rows for the first time, about people
recruited by research projects, so each panel's terms are read for that use before it is published.

## D44 — AlphaMissense stays out of 0.16; asked again at 0.18's scoping (2026-12-31)

**Decided by default:** [desk #1455](https://github.com/fogbank-isles/desk/issues/1455) asked whether a module may carry AlphaMissense's predictions from 0.16. Nobody answered by
its deadline, so its stated default holds: no. These are the question's words, not the maintainer's.

**Why it was the default:** nobody is waiting for the table, and 0.16's 30 items were built and in review. It says nothing against
the source: its predictions are CC BY 4.0 (RM23).

**Rejected:** a table in 0.16, which would have put a computer's prediction beside findings from published studies, a line no module
crosses today, and would have to stay in every release until 1.0. **Cost, accepted:** apps that want such predictions keep adding them
on their own. **What stays open** is that line itself, for 0.18, the next feature minor.
