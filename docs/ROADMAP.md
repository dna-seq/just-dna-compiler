
# just-dna-format — Roadmap

**Forward-only, and now active-only.** Every item here is open work. What shipped moved to
[ROADMAP_HISTORY.md](ROADMAP_HISTORY.md) with its rationale intact, so this file answers one question:
*what is left to do, and how bad is it?*

- **[RM_TOC.md](RM_TOC.md)** — the complete index of every `RMn`, active and shipped, with the document
  that defines each and every document that mentions it. **Start there if you are looking for an item.**
- **[ROADMAP_HISTORY.md](ROADMAP_HISTORY.md)** — the shipped items, plus the 0.4.1 and 0.5.0
  release narratives.
- **[CHANGELOG.md](CHANGELOG.md)** — what shipped in each release, newest first.
- **[USE_CASES.md](USE_CASES.md)** — where most `RMn` were derived (the *what-blocks?* lens);
  **[PROPOSAL_0_5.md](proposals/PROPOSAL_0_5.md)** — where their shape was argued.

**Split on 2026-08-13, and it changes where to look.** This file is now the **line being built**; a
deferral is filed against the release that will decide it:

- **[PROPOSAL_0_6.md](proposals/PROPOSAL_0_6.md)** — **the authoritative entry for every active item below.**
  Each was argued to a decision on 2026-08-13, with the facts probed, the repairs rejected and why, and
  the consequences that follow without being chosen. **Where an entry below and the proposal disagree,
  the entry below is stale** — several of these sections were written before the decision and describe
  a shape that was rejected. The proposal also carries RM53–RM67, from
  [VCF_4_4_AUDIT.md](probes/VCF_4_4_AUDIT.md), which are not repeated here.
- **[PROPOSAL_0_6_PT2.md](proposals/PROPOSAL_0_6_PT2.md)** — **the second 0.6 design round, decided 2026-08-16.**
  Everything filed *behind* the first round accumulated in the minor-deferral file because that was the
  next release
  at the time; PT2 re-asked which release each belonged to now that 0.6 is uncut, and took five back:
  RM55's fix, RM72, RM82, RM84 and RM87. It is authoritative for those five, and for three of them the
  probe overturned what the roadmap entry says.
- **[ROADMAP_0_13.md](ROADMAP_0_13.md)** — items legal in a minor, each waiting on a design question, a
  corpus or a caller: 0.11's scope and the methylation minor. Its predecessor `ROADMAP_0_10.md`, 0.10's scope,
  closed at the 0.10.0 cut on 2026-11-28 into [history/](history/ROADMAP_0_10.md), as `ROADMAP_0_9.md` had at the
  0.9.0 cut on 2026-11-26 ([history/](history/ROADMAP_0_9.md)) and `ROADMAP_0_8.md`
  at the 0.8.0 cut on 2026-11-05 ([history/](history/ROADMAP_0_8.md)), whose one waiting item, RM28's predicate
  half, moved on then. What follows describes the 0.8 file as it was. **0.8 is a stabilization and competitor-parity release, decided 2026-09-11 with
  the maintainer**; the theme is stated in that file's header and does not itself admit an item. RM10 closed there, folded into RM28. **It succeeded `ROADMAP_0_7.md` at the 0.7
  cut** — that round is closed in [history/](history/ROADMAP_0_7.md), which keeps four of the five
  records the line above names; only RM84 is still waiting and still here. **Read the membership rule in its header, not a list here**:
  these two bullets carried per-item enumerations until 2026-08-27 and both had gone stale, which is
  what let RM69 sit in the 0.7 file gated on a 1.0 item without anyone noticing.
  [RM_TOC.md](RM_TOC.md) is the complete list, and it is the only one.
- **[ROADMAP_1_0.md](ROADMAP_1_0.md)** — items that need a major, the one that is release-blocking for
  it, and (since 2026-08-27) items *gated on* a major without needing one. Plus the upgrade ledger.
  **The 1.0 cleanup tracker below did not move** and stays the home for the unnumbered major-only items.

Code comments citing "ROADMAP item N" / "ROADMAP 0.3 item 5b" are historical breadcrumbs — follow them
to [CHANGELOG.md](CHANGELOG.md) / [COMPILER.md](COMPILER.md).

**Status:** **0.9.0 is cut, and not yet tagged or published** — all three packages at `0.9.0`, cut on
2026-11-19 from the `0.9` branch; publishing is the maintainer's, and the tag `v0.9.0` follows the publish. What a
consumer checks and changes is [INTEGRATION_0_9.md](history/INTEGRATION_0_9.md), and the cut's own entry is in
[CHANGELOG.md](CHANGELOG.md). The previous cut was **`v0.8.10`** (2026-11-19, all three packages at `0.8.10`),
the last of ten patches on the 0.8 line, which is published and tagged before 0.9.0 is; PyPI's latest at the
0.9.0 cut was 0.8.9.

**0.8.0 was cut, tagged and published** — all three packages at `0.8.0`, on 2026-11-05. The
tag is `v0.8.0` at `e97339a3`, and PyPI has the three releases as of 19:56 UTC that day; what a
consumer checks and changes is [INTEGRATION_0_8.md](history/INTEGRATION_0_8.md), and the cut's own entry is in
[CHANGELOG.md](CHANGELOG.md). The previous cut was **`v0.7.3`** (2026-09-27: format 0.7.1, compiler
0.7.2, enricher 0.7.3), the last of the 0.7 patches after `v0.7.1` (2026-09-21) and `v0.7.2`
(2026-09-25).

**0.7.0 was cut, tagged and published** on 2026-09-12, all three packages. The tag is
`v0.7.0` at `2001215` and it moved through four positions before settling there, each because a gate
found something rather than because anyone changed their mind; the sequence and the reason for each
move are in
[INTEGRATION_0_7 § 5](history/INTEGRATION_0_7.md#5-readiness). PyPI has all six artifacts as of 15:49–15:50
UTC that day, and their hashes are the ones that section lists. The previous cut was **0.6.6,
`v0.6.6`** (2026-08-21), carrying nine patch fixes: the 2026-08-19 doc-audit round (RM104–RM107,
RM109, RM111), the two shipped items of the S57–S60 batch (RM121, RM123), and S61's lookup fix
(RM125). Everything committed after that tag — the 2026-08-21 output-contract, decision and lookup
rounds' successors, the 2026-08-24 consumer round, the source-adoption round and the whole 0.7 build
round — went out in 0.7.0 rather than in any 0.6 number.

**Re-read this paragraph whenever a version moves, because it has lied three times.** It read *"0.6.4
is the current line"* for two releases, then *"0.7.0 is bumped and not tagged"* for as long as it took
somebody to run `git rev-parse v0.7.0`, and then *"0.7.0 is cut, tagged and published"* as the current
status through three 0.7 patches and the 0.8.0 cut — the same failure the *Active items* heading had,
and the reason each is called out rather than quietly corrected. `schema_version` stays `"1.0"` and
has since 0.4. **Tagged is not published** — they are separate steps and the second is the
maintainer's, so check [CHANGELOG.md](CHANGELOG.md) before promising a field to anyone; for 0.8.0 both
have happened. 0.5.0 went to PyPI on 2026-08-07, with `just-dna-enricher` 0.5.0 the first release of
that package.

**0.6.0 was cut and tagged `v0.6.0` on 2026-08-17**, and `0.6.1` followed on 2026-08-18 with RM93–RM100
(see [ROADMAP_HISTORY § 0.6.1](history/ROADMAP_HISTORY_0_6.md#061--the-eight-the-documents-caught-the-two-the-fixes-found-and-rm88)).
This paragraph read *"open on the `0.6` branch, unreleased"* for a release and a half
after that stopped being true, which is the same failure the *Active items* heading had — a status line
nobody re-reads is a status line that lies. What 0.6.0 landed:
`manifest.readme` (S25), `manifest.derived` (S26), then
[RM44](history/ROADMAP_HISTORY_PRE_0_6.md#rm44--fully_resolved-answers-a-question-nobody-asked-it-and-prose-is-the-only-record-of-the-real-one),
[RM51](history/ROADMAP_HISTORY_PRE_0_6.md#rm51--licensingcsv-land-the-better-name-in-a-minor-so-the-major-only-has-to-remove)
and [RM49](history/ROADMAP_HISTORY_PRE_0_6.md#rm49--a-spec-directory-is-flat-so-a-legible-derived-layout-is-one-the-compiler-refuses)
— the last two shipped together, because "the same table in two possible places" is one problem whether
the two places differ by name or by directory, and it wants one resolver and one collision rule. Every
reference example kept all four of its signatures across that batch.

**Then the design round itself was built**, in eleven parallel lanes plus a charter amendment that went
first and alone: RM4, RM5, RM24, RM25, RM27, RM43, RM45, RM46, RM47, RM48, RM50, RM59 and the VCF 4.4
cluster RM53–RM65 — the whole of [PROPOSAL_0_6.md](proposals/PROPOSAL_0_6.md)'s build list, with the rationale in
[ROADMAP_HISTORY § 0.6.0](history/ROADMAP_HISTORY_0_6.md#060--the-design-round-built). Across the corpus that batch
moved `content_signature` on exactly **two** modules (`mt_heteroplasmy` and `htt_repeat_expansion`, both
re-authored deliberately because their VCF pointers named the wrong field), `artifact.digest` on seven,
and it *gained* a `resolution_signature` on the four table-only modules that never had one. The suite
went 1535 → 2046. `schema_version` is still `"1.0"` and cutting the release is the user's call.

**Shipped since: `just-dna-enricher` + `just-dna-compiler` 0.5.1 and 0.5.2** — 0.5.1 was
[RM38](history/ROADMAP_HISTORY_PRE_0_6.md#rm38--a-cache-for-every-gated-source-the-hosted-enricher)
(a cache for every licence-gated source, so a hosted enricher never reaches one live per request) plus
[RM39–RM42](proposals/PROPOSAL_0_5_1.md) from a consumer field report; **0.5.2** is the panel-scale batch behind
S3–S6 in [CONSUMER_SUGGESTIONS.md](CONSUMER_SUGGESTIONS.md) — the quadratic DuckDB probe that stopped a
gene panel finishing, a `clin_sig` cross-check that no longer reports a structurally guaranteed zero, a
drafted genotype on the contigs where only one is expressible, and the `.env`-ordering bug behind three
separate "the cache is right there" reports (see [CHANGELOG.md](CHANGELOG.md)). **0.5.3** answers S9 the
same way: it does not widen resolution to the 0.4 families (that is RM43, whose prerequisite column
is 0.6 work since the charter amendment) but makes the scope legible — per positional table, how many rows a VCF cannot join and
how many of those `resolution.csv` could place — and adds `heteroplasmy.csv` to the enricher's subject
list so that family can be resolved at all. The three packages version independently, so
the network tier took a patch while `just-dna-format` stayed at 0.5.0; RM41 is the one item that also
touches the compiler, which is why that package moved too. None of it touches a parquet, a model or a
manifest field, which is why none of it is in the 0.6 table below. **That table is *format/compiler
schema* work**, and enricher-only work sits outside it entirely; do not read "additive work is 0.6" as
covering the network tier.

**The "digest window" is retired — the charter was amended on 2026-08-11 and the sort below follows the
amended rule.** What gates a change is what it does to a *reader*, not to a recompile's bytes:

- **A new optional column is additive and lands in a minor.** An unset optional column is omitted from
  `content_signature` and the per-input hashes cover authored bytes nothing rewrote, so the **authored**
  identity does not move; only a recompile's `artifact.digest` does, and Principle 4 already scopes that
  to a fixed `compiler_version`. Measured, not assumed — see CLAUDE.md for the numbers.
- **A new optional *table* is additive too, and more cheaply**: `file_entries` skips missing files, so a
  module that does not carry the new parquet keeps even its `artifact.digest` byte for byte.
- **Major-only is removal, promotion to required, and retyping** — the moves that break an existing
  reader or invalidate published data.

The practical effect is that several items below were deferred on a rule that no longer holds, and have
been re-sorted on their *own* merits instead; where an item stays deferred, the reason is now stated and
is never "it moves the digest".

Spent while the pre-publication window was open, recorded so it is not re-litigated: the VRS identity switch
(RM19) and the cofactor columns (RM29) — the two that actually needed it — plus
`ResolutionRow.authority` (provenance, so no signature moved), the continuous-bin semantics
(`mt_heteroplasmy` re-authored), indel reconciliation (`shox_par1` gained a resolved coordinate), and
pseudoautosomal locus selection (`shox_par1` halved, 20 rows to 10) — RM33, RM35, RM31 and RM32
respectively. Of the last four only RM31 and RM32 moved an `artifact.digest`; none moved a
`content_signature`, which is pre-resolution by definition.

**The 2026-08-06 readiness audit spent none of it**, which is worth recording because the findings were
severe: it fixed a Principle 7 break where `compile → reverse → compile` relabelled a non-GRCh38 module's
assembly and re-minted its identity key, three further build-confusions in the enricher (including a
frequency pass that would have fetched a *different variant's* counts), and a `validate` that passed
modules `compile` refused (see [CHANGELOG.md](CHANGELOG.md)). Every fix is confined to behaviour
that was only reachable **off** GRCh38 or through the error channel, so all ten pre-existing reference
examples keep their exact `artifact.digest`, `content_signature` and `resolution_signature` — verified by
comparing before and after, not assumed. The one addition is a new example
(`reference_examples/grch37_build/`), and a new module cannot move an existing digest.

Each entry below is `## RMn — name`, a metadata line (**severity**, **status**, **owner**, **motivating
case**), then the detail. Severity is *how much it costs to do*, not how urgent.

# 0.6 — what a minor permits

**Kept as the record of a settled question.** Every ✅ below that named a 0.6 item has since been
built — see [ROADMAP_HISTORY § 0.6.0](history/ROADMAP_HISTORY_0_6.md#060--the-design-round-built) — so this table
now answers *why each was legal in a minor*, which is the part worth not re-deriving. The rows that
stay open (RM23, RM16, RM28, RM15) are the ones deferred to a later line.

Sorted by the amended rule: what a change does to a **reader**, not to a recompile's bytes. Nothing
here is gated on the digest any more, so every ❌ or ⚠ below carries a reason of its own — a design
question, a corpus question, or a genuine break:

| Item | Shape | Minor-legal now? |
|---|---|---|
| **RM23** `predictions.csv` | new optional table | ✅ |
| **RM24** `gene_validity.csv` | new optional table | ✅ |
| **RM25** ClinVar assertion tier | new optional table | ✅ |
| **RM16** authored PRS weights | new optional table | ✅ |
| **RM28** meta-conclusions | new optional table + injected cofactors | ✅ — parked on the corpus, not on the window |
| **RM5** symbolic / structural alleles | *widens* a grammar | ✅ — P3 bars tightening, not widening |
| **RM27** redistribution gate | a gate over a column that already ships | ✅ — reads `sources.csv`, writes no parquet |
| **RM4** gene-panel materialization | compiler behaviour, opt-in per spec | ✅ — row-set expansion pinned on `compiler_version`; only a module that *declares* a panel gains rows |
| **RM10** inheritance expectation | a column, its own table, or yaml metadata | ✅ — all three placements are minor-legal now; pick on orthogonality (P5), not on cost |
| **RM43** resolve the 0.4 families | a stamped-identity column per positional table, then the join | ✅ — the column is additive; what is left is the design round, not a version gate |
| ~~**RM44** `resolution_subjects` count~~ | one additive integer on `Compilation` | ✅ **shipped in 0.6.0** — see [ROADMAP_HISTORY](history/ROADMAP_HISTORY_PRE_0_6.md#rm44--fully_resolved-answers-a-question-nobody-asked-it-and-prose-is-the-only-record-of-the-real-one) |
| ~~**RM51** `licensing.csv` alias~~ | a second accepted spelling of an input filename | ✅ **shipped in 0.6.0**, old spelling deprecated, removal queued for 1.0 |
| **RM50** PMID↔PMCID | a diagnosis (no schema change) + one optional id column | ✅ for the guard, which is an enricher patch; ⚠ for the column — additive, but it wants deciding beside the 1.0 requiredness demotion |
| **RM15** multi-build identity | changes the *semantics* of `variant_key` and of every coordinate | ❌ — 1.0, and not for digest reasons: re-keying published identity is the identity-change class |
| ~~**RM38** gated-source cache~~ | enricher-only: new builders + cache resolvers, no parquet touched | ✅ **shipped in `just-dna-enricher` 0.5.1** — never a 0.6 item; kept here so the *reason* an enricher change bypasses this table stays visible |

Two consequences worth stating outright:

- **RM10's gate dissolved.** It was parked partly because "where it lands" decided whether it was a
  minor or a major. Every placement — a column on an existing table, its own optional table, or
  `module_spec.yaml` metadata reaching only the manifest — is minor-legal under the amended rule, so the
  placement is now a pure design question: which one keeps the axes orthogonal (P5). Decide it on merit.
- **The 1.0 pile split when the rule changed**, and the two items that used to sit together show why.
  `weights.parquet`'s `end` is an *additive optional column*, so it is 0.6 work now, gated on the one
  thing that was always its real blocker: the coordinate convention a second coordinate needs
  (interbase-half-open vs inclusive), which RM15 must settle. **Removing** the dead
  `likely_pathogenic`/`likely_benign` pair stays major, because removal is exactly what the amended
  rule reserves for a major. Same tracker, opposite answers, and the reason is now legible.

# Active items

**No count here: the open items are the `## RMn` sections below, and `test_triage_tools.py` walks
them.** This line stopped stating a count on 2026-09-30, the day it was caught stale again (it
read "four as of 2026-08-21" for two rounds after it stopped being four, then *not one of them is a
decision* through the three that are, then *three* for the hour it took a fourth to be filed, then
*two* until RM151 shipped, then *one* naming RM152, then *one* naming RM153, then none, then seven for
the 2026-09-01 source-adoption round, then one, **none again on 2026-09-11** when RM164 moved to
the 0.8 file, **one again on 2026-09-12** when RM232 was filed, none again the same day when it
shipped, and **one again that evening** when RM235 was filed, then **none on 2026-09-20** once
RM235 and RM244-RM246 had all shipped, then **one again the same day** when RM247 was filed, none once it shipped in 0.7.1 — this line went on
naming it until 2026-09-24 — and **one again on 2026-09-24** when RM258 was filed, then **two on 2026-09-25** when RM263 was filed, and **three the same day** when RM264 split from RM256, then **two** when RM264 shipped on the rebuilt patch line, and it went on saying *two, RM258 and
RM263* while the 2026-09-27 postmortem sweep and the rounds after it filed some thirty more, and after
those two had moved to the 0.8 file. That is why the paragraph under it says to count off the
sections rather than off this sentence, and why the sentence no longer offers one).

**RM232 was filed open and shipped in the same session, and the filing is the part worth keeping.**
It was written into this file the moment it was confirmed rather than when its fix was approved,
because until then it existed only as two named exemptions in a passing test — a state this file
cannot see, and a release reading *no open RMs, all green* therefore cannot either. Whether to fix a
confirmed defect now is a question; whether to file it is not.

**The last one was RM164, and it is filed against 0.8 now.** The 2026-09-01
source-adoption round (RM163–RM168) was asked for as a batch — *what else should we adopt as
enrichment sources, besides CIViC and PubMind* — and filed together because its items shared a shape
and a discipline rather than a mechanism. Five of the six shipped inside the uncut 0.7.0, and RM164
**parked on a measured negative**: no source publishes a heteroplasmy level per tissue, so the table
kind stays without one. It stayed open rather than closed because a source would reopen it, and its own
entry names in advance the finding that would close it instead. It sat in *this* file for ten days
after the decision that sent it to 0.8, which is the failure mode the split exists to prevent — a
decided deferral that no release file can see — so on **2026-09-11** it moved to
[ROADMAP_0_8.md](#rm164--heteroplasmycsv-is-a-shipped-table-kind-with-no-source-behind-it).
**A decision to park is not filed until the section has moved.**

**The spin-off RM164 filed shipped on 2026-09-03.** RM171 adopted MITOMAP's curated mtDNA tables as
the increment they carry over the ClinVar cache — the *variants* half of the source RM164 probed for
its *heteroplasmy* half and did not find. ROADMAP_HISTORY has it. The two are deliberately separate
items: widening one by changing what it is about is how an item stops meaning anything, and RM164's
negative would have been kept artificially alive by a positive that has nothing to do with it.

**The discipline the round is worth remembering for**, since it is the reason these entries read the
way they do: not one of the six had been probed when it was filed, every entry said so in its own
words, and each separated what was *measured* from what was merely *candidate* while asserting no
licence. The failure it was written against is a remembered licence or a remembered API hardening into
a permanent false constraint in these files (`@probe-names-the-table`), so each item's first step was
the probe — and five of the six entries turned out to say something their own probe contradicted.

The candidates deliberately **not** filed are not restated here: the predictor tier is RM23, authored
PRS weights are RM16, and Google Scholar, OpenAlex/Unpaywall fulltext and an offline gnomAD frequency
snapshot are dispositioned in the 0.5 idea-book below. Academic-only sources (OMIM, dbNSFP) and
subscription-gated ones (HGMD) are out on terms; callers (PharmCAT, Cyrius, PyPGx) are out on scope,
which is *Annotating core, not format scope* further down.

**RM152 and RM153 both arrived and both shipped on 2026-08-31**, which is the sequence worth keeping.
RM152 stood here carrying **no release class**, on the stated grounds that both its candidate
adoptions had been refuted and an item with no repair has none to state — the correct state for it.
What changed that was a measurement, not an argument: the probe it had named was run, both refutations
held, and a third route nobody had proposed turned out to be buildable with no schema change. RM153
was its residue, and it answered its own two questions in opposite directions — the ClinGen CAID pass
taken, liftover refused with its ceiling measured at 13 evidence rows. Both entries are in
[ROADMAP_HISTORY](ROADMAP_HISTORY.md); the measurements are in
[CIVIC_SURVEY](probes/CIVIC_SURVEY.md) and [CIVIC_UNRESOLVED](probes/CIVIC_UNRESOLVED.md).
RM151, filed on 2026-08-31 the same day RM117's other half shipped, was built the same day. Both items
the RM124 wave-1 audit filed — RM136 and RM137 — shipped on 2026-08-31, and so did RM117's
observability half and RM146; RM138 was closed the same day with its numbers measured. RM110, RM103's
manifest half and RM108 were three more settled ones and all three shipped on 2026-08-31.

**Count them off the sections, not off the sentence**: this line said *three* for as long as it took
to notice that a narrowed item is still an item, *not one of them is a decision* for as long as it
took three decisions to be filed beneath it, and *two* while one of the two was already built — the
same arithmetic failure recorded two paragraphs down, three times more.

**The release-class token in a status line is a fixed field, not prose — a tool reads it.** An open
item's `**Status**` reads `open —` and then, immediately and in bold, `a minor, release undecided`
(or `a patch, …`), because the triage loop's threshold counters grep for exactly that to decide when
to ask whether the next minor should start. An item saying the same thing in other words is invisible
to them, and a counter seeing nothing reads as an all-clear. So write the token verbatim, keep it
**on one line** so a line-based grep sees it whole, and put whatever else the status needs —
*narrowed*, *shape decided*, *the manifest half only* — after its closing `**`. The 2026-08-21
decision round rewrote all four lines below and took the count from six to zero while four items sat
here; that is the second failure of this counter, the first having been that it counted a version
number that then shipped. The third was an item filed with no such token at all — RM235, on
2026-09-12 — so the field is now **asserted by a test** rather than only described:
`schema/tests/test_triage_tools.py` walks every `## RMn` between this heading and
`# Not format scope` and refuses the one the counters cannot see. Write the token, or the suite says
which item is invisible and to whom.

**The 2026-08-21 decision round is what emptied the other half.** Six items stood here, every one of
them a decision rather than a missing line of code, and one pass answered all six: **RM102** closed
outright, **RM122** parked on demand and moved to the minor-deferral file ([ROADMAP_0_8.md](history/ROADMAP_0_8.md) since
the 0.7 cut), **RM117** narrowed
to the half that costs nobody a decision, and **RM103** split — the manifest half stays here, the
refusal is a tightening and moved to [§ The 1.0 cleanup](#the-10-cleanup-candidate-tracker). The
reasoning is in
[ROADMAP_HISTORY § the 2026-08-21 decision round](ROADMAP_HISTORY.md#the-2026-08-21-decision-round--six-undecided-minors-answered-in-one-pass).

**Two of the six turned out not to be design-blocked at all, and that is the finding worth keeping.**
RM110's encoding was already pinned by a test on one producer — `test_gnomad.py` asserts an empty flag
list is `None`, *not* `""` — so nothing was undecided; it was parked because normalizing the other
producer moves a fact signature and the round that found it was a *patch* round. That is a
release-class reason wearing a design label, and it held the item for two days of looking harder than
it was. RM102's was the mirror image: the item read as a security question and the record held one lost
hour and no incident, which is a disposition nobody had asked for out loud. **Ask what a filed
decision would actually change before treating it as one** — a status line saying *undecided* is not
evidence that anything is.

**The six patches filed beside them shipped on 2026-08-20**
(RM104–RM107, RM109, RM111) and moved to
[ROADMAP_HISTORY § the 2026-08-19 doc-audit patch round](history/ROADMAP_HISTORY_0_6.md#the-2026-08-19-doc-audit-patch-round--six-of-the-eight-fixed).

RM88 and RM93–RM100 all **shipped in 0.6.1** and moved to
[ROADMAP_HISTORY § 0.6.1](history/ROADMAP_HISTORY_0_6.md#061--the-eight-the-documents-caught-the-two-the-fixes-found-and-rm88),
with their rationale and with the five places the eight filings turned out to understate what was
there. **An empty list here is not an all-clear** — it means nothing is *filed*, and this file has read
empty twice before while carrying real work one heading down. The live consumer inbox
([CONSUMER_SUGGESTIONS.md](CONSUMER_SUGGESTIONS.md)) is the other half of that question, and
[ROADMAP_0_13.md](ROADMAP_0_13.md) / [ROADMAP_1_0.md](ROADMAP_1_0.md) hold the deferred items.
Every one of them broke a rule this repo had already written down — which is the finding worth keeping
out of the item entries and stating once: **the gotcha book is not the thing that catches a
regression.** In four of the eight the file carrying the violation also carried the rule, sometimes in
an adjacent comment. So the durable half of each is a test, and in six of the nine that test walks a
registry rather than a list.

**RM88 and RM89 were both filed 2026-08-17 out of the 0.6 PT2 batch's lane D**, both *found by
building RM84 rather than by planning it* — neither a defect in what shipped, and neither a blocker
for it. Both are closed now, and RM88's close is worth one line here because the *shape* recurs: the
code half was always cheap and the entry had mispriced it, so what actually held the item for a
release was an undecided policy wearing a technical objection.
**RM89 closed the same week**: the consumer's answer arrived as
[S35](CONSUMER_SUGGESTIONS_HISTORY.md) the day after it was filed, the open question it was waiting on
was the only thing holding it, and building the answer found the defect underneath it — see
[ROADMAP_HISTORY](history/ROADMAP_HISTORY_0_6.md#rm89--the-publisher-cannot-upload-a-table-only-module-at-all).
RM74–RM79, the whole 0.6 dogfooding fix round, shipped on 2026-08-15 and moved
to [ROADMAP_HISTORY.md](history/ROADMAP_HISTORY_0_6.md#06-dogfooding--the-fix-rounds-own-findings-repaired) — but
read that as *the sprouts are repaired*, and the ground with them: RM76's narrow repair is what shipped
in that round, and the question it asks from underneath —
[RM73](history/ROADMAP_HISTORY_0_6.md#rm73-phase-boundary--authoring-is-a-process-and-it-now-has-an-end), the root
several of these grew from — closed on 2026-08-16, both halves. What remains of it is the
**promotion**: making a closure a precondition of compiling is major-only and is filed, with its own
blocker, in [ROADMAP_1_0.md](ROADMAP_1_0.md). Everything that was open on the
`0.6` branch *before* that round was built in the 0.6 batch and moved to
[ROADMAP_HISTORY.md](ROADMAP_HISTORY.md) with its rationale; what was deferred moved to the roadmap of
the release that will decide it — [ROADMAP_0_8.md](history/ROADMAP_0_8.md) (RM16, RM23, RM28, the deferred
halves of RM55, RM56, RM65, plus RM66 and RM67, and the dogfooding items RM68–RM72) and
[ROADMAP_1_0.md](ROADMAP_1_0.md) (RM15, RM52, RM55's removal half). *That sentence records the
2026-08-13 split and is not a current inventory — RM69 has since moved to the 1.0 file, and five of the
0.7 entries shipped in the PT2 round. Follow [RM_TOC.md](RM_TOC.md) for where an item lives today.*

**This section read "None in this file" for a day after the six were filed**, because they were appended
below the *Not format scope* heading and nothing moved the boundary — so the roadmap's own summary line
said it had no open work while carrying two high-severity items. Recorded rather than quietly fixed: it
is the [RM_TOC.md](RM_TOC.md) failure mode (an item nobody can find) arriving in the file the index
points *at*, and it is why a new item starts here as a `## RMn` section and gets its RM_TOC row in the
same commit.

**It happened a second time, to RM160, and the repair is the same one line.** Filed 2026-09-01 as
`open — worth doing` with owner *enricher*, it was appended below the same heading and sat under *Not
format scope* — a section whose own intro says it lists things "so they are not mistaken for format
scope" — until the 2026-09-01 source-adoption round moved the boundary back down to RM7. Twice is a
pattern rather than a slip: **appending an item to this file puts it wherever the last heading left
you**, so check which `# ` heading you are under before writing the section, not after.

The trackers further down are the other live part of this file: the reserved-namespace tracker and the
1.0-cleanup candidate tracker, which the Constitution deliberately keeps out of itself.

## RM285 — the MITOMAP lane's two open remainders: `VUS*` withheld, and the unrated-miss identity rows

**Severity** low · **Status** open — **a patch** (either answer is drafter behaviour), two decisions first; the anchoring pass shipped as RM293 ·
**Owner** enricher (`mitomap_miss_build`, `mitomap_draft`) · **Motivating case**
RM171's *"Still open, and none of it blocking"* paragraph and PROPOSAL_0_7_PT3 § *What a first cut
still owes*, never filed, found by the 2026-09-27 postmortem sweep (P12) · *related* RM171, RM273, RM293

RM171 listed what it left, and nothing carried the list. Checked on 2026-09-27 against the local
`mitomap_miss` snapshot (47 unmintable rows, 388 unrated misses).

1. **Closed by RM293 (2026-09-27, `v0.7.3`).** The `:` deletions (`refna="TA"` against `regna=":"`)
   are anchored on the vendored rCRS base at `position - 1` in `mitomap_miss_build`, checked against
   rCRS and joined through RM273's event key: 39 of the 47 `unmintable` rows left that bucket, and the
   8 that stay are `ref_equals_alt` and `non_nucleotide`. RM293 was filed as RM273's residual and did
   not name this entry; the two now point at each other.
2. **`VUS*` is withheld rather than understood.** A MITOMAP legend, or McCormick 2020 read in full,
   decides whether it maps to a `clin_sig` member. Until then the withhold is right, and this is a
   reading task, not code.
3. **The unrated misses are an identity increment with no mappable class.** They are counted and never
   drafted. Whether an identity with no classification earns a drafted row at all is the smaller call
   RM171 deferred.

Indel normalization, RM171's fourth remainder, is RM273 (1). The MITOMAP snapshot has been on HuggingFace since
2026-09-03 (`just-dna-seq/mitomap`), so RM171's publish remainder is already closed.

## RM311 — a `gene_validity.csv` correction the source has since adopted, or superseded, says nothing

**Severity** low · **Status** open — **a patch** if both arms reuse existing codes (a new one would make it a minor), a decision first · **Owner** schema (`gene_validity`, `overrides`) + compiler ·
**Motivating case** RM290's refuted premise, 2026-09-29 · *related* RM290, RM108, RM117

When ClinGen adopts an author's corrected classification, it publishes a newer curation in the same
currency group, and the corrected row stays, marked `SUPERSEDED` (`classify_currency` deletes nothing).
The overlay `update` still matches that old row, so no finding fires. The author is never told the
source caught up, and never told their correction now targets a superseded curation.

**Two arms, both a value comparison against the group's `CURRENT` row.** If the overlay's value equals
the current curation's, the author was vindicated (`overlay_answer_vindicated`'s meaning). If it
differs, the correction patches history while a newer curation says something else
(`gene_validity_superseded` is the nearest existing code). A group whose currency is undecidable
withholds, as `classify_currency` already does. **What to decide:** whether the second arm is the
existing superseded finding or a new code, which sizes this item.

## RM309 — a `risk`/`protective` state whose own conclusion negates it goes unflagged

**Severity** low · **Status** open — **a patch** (a hint), parked on a precision measurement · **Owner**
compiler (`conclusion.py`) · **Motivating case** RM279's second rule, 2026-09-28, never measured ·
*related* RM279, RM308

D14 proposed two rules, and RM279 built the first. The second is a row whose `state` is `risk` or
`protective` under a conclusion that negates it: `thrombophilia` `rs1799889 G/G` carries `state: risk`
under *"…is not increased"*. A negation reader is noisier than a genotype token, since *"not associated"*
on a neutral row is correct, and *"does not reduce risk"* can support either state. **Parked on the
same gate RM279 had**, a hand-judged precision over the reporter's six curated modules plus the
registry corpus. The gate is satisfiable today, because both the corpus and the rule exist. Like
RM279 it is patch-class only as a hint, and its compile half would join RM308.

## RM388 — placement readers bypass `usable_loci`

**Parked, the pm (2026-11-05)**, under the maintainer's rule for audit findings: "for once per known universe scenario defer to 'when roadmap is empty/someone steps on this defect'". **Unparks when** a real `resolution.csv` that reaches compile carries a row off the module's build or a `not_found` row with coordinates (the enricher writes neither; only a hand-written or multi-build table does), or when the roadmap is empty, or when a scope the maintainer highlights touches it.

**Severity** low · **Status** open — **a minor, parked** · **Owner** compiler (`allele_checks.py`, `positional.py`, `resolution.read_resolution`) · **Motivating case** audit round 2, class 3 (the lead's scratchpad audit2/report.md (audit round 2 of 0.8, 2026-11-05)) · *related* RM362

**The gap.** RM362 made `resolution.usable_loci` the one rule for which loci an identity sits at: the module's build, and placements only. `allele_checks.py` (~:60-65, :102-105, :405-409) and `positional.py` (~:239-251) read loci without it and filter neither build nor `not_found`, and `read_resolution` does not filter by build.

**What it would be.** Every placement reader goes through `usable_loci`, with an AST guard that no reader of resolution loci bypasses it.

**Residuals** none yet.

## RM390 — the enricher never states a table-level finding the compile acts on

**Parked, the pm (2026-11-05)**, under the maintainer's rule for audit findings: "for once per known universe scenario defer to 'when roadmap is empty/someone steps on this defect'". **Unparks when** an author reports an `enrich` that passed and a `compile --strict` that then refused on the same table. It is not a defect: compile still refuses correctly, and the enricher would only say so earlier. If it unparks, design it after RM387, which settles what RM374 compares, or when the roadmap is empty, or when a scope the maintainer highlights touches it.

**Severity** low · **Status** open — **a minor, parked** · **Owner** enricher (`enrich/orchestration.py`, `verification_records.py`) · **Motivating case** audit round 2, class 5 (the lead's scratchpad audit2/report.md (audit round 2 of 0.8, 2026-11-05)) · *related* RM374, RM373, RM387

**The gap.** RM374's `rsid_placements_disagree` runs only in the compiler (`resolution_step.py` ~:167), so an `enrich` run that writes a mixed or disagreeing `resolution.csv` says nothing, and the author learns of it only when compile refuses. RM373's mixed-release reason likewise appears only in the `ran` arm of `verification_records.py` (~:433-438).

**What it would be.** The enricher runs the same predicate the compiler does on the table it is about to commit, and warns with the same code and text. RM373's withheld-release reason appears in every arm. Design it after RM387 settles what RM374 compares.

**Residuals** none yet.

## RM396 — six paced clients keep their default interval or their gate private, so a host sharing one gate reads a private name

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-11-05; triage proposed 0.9). The reporter's
interim, reading `pgs._REQUEST_INTERVAL`, works, and only one host shares one client's pace today. **Unparks when** a host
needs a second client's pace or `clingen_allele`'s, when someone renames a private name the registry reads, or when the
roadmap is empty. Until then, keep `pgs._REQUEST_INTERVAL` and `_gate` as they are · **Owner** enricher (`pgs.py`,
`litvar.py`, `civic_api.py`, `clingen_allele.py`, `pharmvar.py`, `atlas_client.py`, ENRICHER.md) · **Motivating
case** S131 in CONSUMER_SUGGESTIONS_HISTORY.md (just-dna-registry's liaison seat, 2026-11-05) · *related* RM203,
RM156, RM384

**The gap, read on `origin/0.8` at `64c835b9` (the same on `main`).** A host that answers many checks holds one
`PacingGate` per upstream and builds a fresh client around it per check, the shape `gate=` and the S15 sharing
contract invite. Building that gate needs the client's interval, and reading the gate back (`gate.spent`, RM203)
needs the gate. The dataclass clients answer both publicly: a `gate` field, and an interval as a public
constant or a settings field. Six do not:

| Client | Default interval | Gate kept as | Takes `gate=` |
|---|---|---|---|
| `pgs.PgsCatalogClient` | `_REQUEST_INTERVAL` (private) | `_gate` | yes |
| `litvar` | `_REQUEST_INTERVAL` (private) | `_gate` | yes |
| `civic_api` | `_REQUEST_INTERVAL` (private) | `_gate` | yes |
| `clingen_allele` | `_REQUEST_INTERVAL` (private) | `_gate` | **no**: no host can share its pace at all |
| `pharmvar` | `PHARMVAR_MIN_INTERVAL` | `_gate` | yes |
| `atlas_client.AtlasClient` | `ATLAS_REQUEST_INTERVAL` | `_gate` | yes |

ENRICHER.md's RM203 paragraph sends a meter to `client._gate.spent` and names five of the six; `atlas_client`
is missing, which is the hand-kept-list failure (`@registry-completeness`).

**What it would be.** Every paced client takes `gate=`, keeps it as a public `gate`, and names its default
interval publicly (`PGS_REQUEST_INTERVAL` and the like, beside the existing public ones). The private names stay
as aliases, since a downstream reads `pgs._REQUEST_INTERVAL` today (P3 does not bind a private name, but nothing
is gained by breaking it). The reporter's (a) and (b) together, over the six rather than PGS alone. A test walks
every `PacingGate(` construction in the enricher (AST) and asserts its client exposes `gate` and its interval
under a public name, so a seventh client cannot reopen it; the ENRICHER.md sentence about `_gate` goes.

**Sizing.** New public names in the enricher are new surface: a minor. P9 prices it near free (no authored or
published field moves). About an hour with the walking test. Not asked, and not proposed: a PGS field in
`LookupClients`, whose bundle is shared while the PGS score cache is per run.

## RM261 — strip comments from the enricher wheel (measured, deferred)

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** the wheel's size becomes a reported problem (an install that hits a size limit), or the packaging is reworked for another reason, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** low · **Status** open — **a minor, parked** · *before parking:* open — deferred by the maintainer on 2026-09-25 as risky ("dangerous,
defer") · **Owner** enricher (packaging) · **Motivating case** the 0.7.2 enricher wheel is 893 KB
zipped, all of it Python source

**Measured on `just_dna_enricher-0.7.2`.** Of 2.58 MB of `.py`, docstrings are 31%, comments 19%, and
code plus whitespace 51%. Removing the comments alone takes the zipped `.py` from 847 KB to 664 KB
(−22%). Docstrings stay in any version of this item: they are the `help()` text and the API pages.

**Why it is not simply done.** `hatch_build.py` would have to leave the original `.py` out of the wheel
and force-include stripped copies. `artifacts` / `force_include` collide on the same path (see that
file's own note). The copies must keep line numbers, with a comment-only line becoming an empty line,
or a traceback from an installed wheel points at the wrong source line. Editable installs must not be
touched. It reaches the **enricher only**: format and compiler are on `uv_build`, which has no hooks,
and covering them means changing their build backend.

**Considered and refused in the same round:** taking the 15 `*_build.py` snapshot builders out of the
wheel (112 KB zipped). `scripts/rebuild-caches.sh` documents `pip install 'just-dna-enricher[dev]'`
then `cache rebuild` as a supported deployment, and `caches.py` imports every builder at module
level. The maintainer kept them in.

## RM248 — a declarative report schema: research, not a design

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** a consumer (just-dna-lite, the registry) asks for a report a module cannot declare today, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** — (unsized, deliberately) · **Status** open — **a minor, parked** — a
research item, asked by the maintainer 2026-09-20. Nothing here is a proposal yet; the exit is a
measurement and a charter ruling, not a draft schema. The class is the most additive outcome this
could have, which is a new optional table or spec block; two of its three exits ship nothing at all · **Owner** unassigned — the placement question is half the research · **Pairs with**
[RM28](#rm28--meta-conclusions-the-predicate-half),
[RM188](#rm188--the-competitor-survey--run-calwbios-and-genomis-pipelines-read-their-reports-and-re-fold-the-logic-into-module-mechanics),
and RM7 below (which is **not** the same item — see *What this is not*)

**For longevitymap v2 (2026-11-03):** v2's §5 is a report specification: a context card, grouping by mechanism, a research view. See [the group](history/ROADMAP_0_8.md#longevitymap-v2--what-its-requirements-need-from-the-format-taken-into-08-as-a-priority-2026-11-03).

**The ask, verbatim in intent:** some kind of report schema — Jinja templates or something — where the
*contents* are static and declarative and all the fancy CSS lives downstream.

### Why it is filed as research rather than as a design

Because the charter has something to say first, and it does not obviously say yes. The Non-goals are
explicit: *"No UI and no gene–disease inference. The format catalogs curated annotations that consumers
**join** against variant data; interpretation and presentation belong to those consumers."* A report
schema that describes a rendered page is that non-goal by another name.

The maintainer's own framing is also the resolution worth testing: **a report is a declaration of
CONTENTS, not of appearance.** *What a report says, in what order, keyed to which annotation rows* is
arguably still annotation; *how it looks* is unambiguously downstream. If that line holds, this is
legal and the non-goal is untouched. If it does not — if a contents schema cannot be written without
smuggling in ordering, emphasis or layout — then the honest answer is that this belongs to a consumer
and the entry closes. **That ruling is the first deliverable.**

**Principle 1 decides the other half before any syntax is chosen.** OakVar's reporter modules are
Turing-complete, and that is exactly the shape P1 rejects: code in the compile path, no
byte-reproducibility, a runtime every consumer must embed. Jinja is not obviously safer — it has
loops, filters and arbitrary attribute access, so "a template language" is a spectrum and the sanctioned
escapes are named: a **non-Turing-complete boolean predicate** and **declarative pattern grammars**. Any
candidate has to be placed on that spectrum explicitly rather than adopted because it is familiar.

### What this is not

**Not [RM7](ROADMAP.md#rm7--evaluation-output--report-card-schema).** That entry is a *per-sample* evaluation
output — a measurement, and therefore a consumer contract by the data-agnostic north star. This one is
about the structure of a report over **annotation content**, with no sample in it. The two are adjacent
enough to be confused and are listed together on purpose.

**Not a fourth library**, on today's evidence. The maintainer's read is that it looks like overkill, and
nothing here contradicts that yet: a declarative contents schema is a schema, which is
`just-dna-format`'s job, and a renderer is a consumer's. A fourth tier would only be justified if the
research finds a real body of shared rendering logic that is neither schema nor consumer — and finding
that out is part of the item.

### The competitor evidence, which is the reason this is worth research at all

This pairs with [RM188](#rm188--the-competitor-survey--run-calwbios-and-genomis-pipelines-read-their-reports-and-re-fold-the-logic-into-module-mechanics)
because the surveys already ran and the reports are where every competitor's declarative layer visibly
ends:

- **ClawBio** — `pharmgx-reporter` is a 2,327-line Python file holding its variant tables inline
  (`PGX_SNPS`, `GENE_DEFS`, `GUIDELINES`: 32 variants, 13 genes, 59 drugs), and
  `clinical-variant-reporter` and `cnv-acmg-classifier` are `planned`. Their reports are good and their
  data is a module in a shape nothing validates. See [`probes/CLAWBIO_SURVEY.md`](probes/CLAWBIO_SURVEY.md).
- **genomi** — a runtime rather than a format, with a curated thirteen-record catalogue. See
  [`probes/GENOMI_SURVEY.md`](probes/GENOMI_SURVEY.md).
- **OakVar** — reporter modules, Turing-complete. The counter-example, and the one this repo's P1
  already has an answer to.
- **SelfDecode and the consumer-genomics vendors** — the reports are the product. Not surveyed here,
  and a survey of what their reports *contain* (as opposed to how they look) is cheap and is probably
  the highest-value first measurement this item can take.
- **`just-dna-lite`** already has a built-in reporting system. It is the reference consumer, so **what
  it does today is the baseline any schema has to beat** — and if it needs nothing from us, that is an
  answer rather than a gap.

### Why it pairs with [RM28](#rm28--meta-conclusions-the-predicate-half)

RM28's surviving half is the **predicate** — a claim keyed on more than one subject, which no brick
holds. Its second corpus entry is exactly a *report* finding: ClawBio's pharmgx-reporter renders one
AVOID across 59 drugs, warfarin, and reaches it through `"special": "warfarin"` — a hardcoded branch
calling `get_warfarin_rec(profiles)`. **The report is where the missing predicate surfaces**: a section
that has to say *"CYP2C9 and VKORC1 together"* is RM28's gap wearing a consumer's clothes, and a report
schema that cannot express it would be shipping the same hardcoded branch one layer up. So the two
items constrain each other: **RM28's answer bounds what a report section can be keyed on**, and the
report is the place where an unexpressible pairing is most visible.

### There is already a presentation surface, and it is small and deliberately bounded

Worth knowing before anything is designed, because it sets the precedent this item either follows or
breaks. `module_spec.yaml` carries `report_title`; `normalize.py` splits **identity** keys from
**presentation** keys with a stated reason per key (`PRESENTATION_AUTHORITY_KEYS`, today just
`short_description`); and `RECOMMENDED_*` vocabularies exist for colours and icons. So the format
already admits *some* presentation, as named keys with per-key justifications and a storing authority.
The question this item should answer is whether a report schema is the same thing at a larger scale, or
a different kind of thing that happens to rhyme.

### What would close this

One of three, and the research is choosing which:

1. **Dissolved** — `just-dna-lite`'s existing reporting needs nothing from the format, and the
   contents/appearance line cannot be drawn cleanly. The entry closes with the reasoning recorded.
2. **Closed additively** — a bounded, declarative contents schema (a table kind, or a spec block) that
   passes P1 and the human-authorable ⇔ machine-precise gate, with a motivating report from a real
   consumer. Then it is an ordinary minor-legal addition.
3. **Parked with a sharper reason** — the shape is real but blocked on RM28's predicate, which is the
   most likely outcome if the warfarin case turns out to be representative rather than singular.

**The cheapest first measurement**, and the one to take before any syntax is discussed: read what
`just-dna-lite` actually renders today, and list every field it needs that a module does not carry.
That is a list, it is finite, and it decides between (1) and (2) without a design round.

## RM181 — a byte digest that moves beside intact signatures says something changed and not what, and provenance has no shift tracker

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** a consumer reports an `artifact.digest` that moved and that the signatures could not explain, or the 1.0 review of the hash family opens, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** low · **Status** open — **a minor, parked** · *before parking:* open — **filed 2026-09-03 for the 0.8 review of what the hash family
covers, and a candidate for the 1.0 one if it turns out to want a manifest field per domain** ·
**Owner** format · **Motivating case** the maintainer's decision on S87 (RM180), in
CONSUMER_SUGGESTIONS_HISTORY.md

**The observation.** With RM180, an author rewording an overlay `reason` produces: `content_signature`
unchanged, every fact signature unchanged, `resolution_signature` unchanged, `artifact.digest` moved.
Read from outside, that says *something changed* and nothing more — the byte digest is a canary, not a
locator. Before RM180 the same edit moved `content_signature` too, which was wrong for the opposite
reason: a provenance edit read as a content one. Either way there is no hash whose movement means *the
provenance moved*, and the maintainer's words for the gap were that metadata has no dedicated shift
tracker.

**The shape named: digest by domain.** One identity per concern — content (have), facts per sidecar
(have), bytes (have), and a provenance or metadata one (do not have) — so a consumer holding two
manifests can say which domain moved by diffing the hash family rather than diffing parquets. That is a
separation of concerns, not a new axis on an existing hash, and it is why this is not a repair to
RM180.

**Why it waits.** Three questions before it is an item. What the provenance domain *contains* — the
overlay's three cells only, or also `sources.csv`'s `fetched_at`, `verification.json`'s `checked_at`,
the README bytes and `module_spec.yaml`'s display half, each of which is outside some hash today for
its own reason. Whether it is a manifest field (additive, minor-legal) or a member of the
`*_signature` family, whose roster rule in SCHEMAS is *one per derived sidecar* — and this is not a
sidecar. And whether `manifest.inputs` already answers it: the raw-bytes entry for `overrides.csv`
moves on a reason edit, so per file the answer exists, and what may be missing is the *reading* rather
than a hash. RM126's release record answers the neighbouring question — what a *release* changed about
compiled output — not this one, what an *edit* changed about a module.

**What would close it.** A consumer asking *what moved* and getting the wrong answer from the family
as it stands; or the 0.8 review deciding the family is complete and this becomes a FAQ entry.

## RM188 — the competitor survey — run Calwbio's and genomi's pipelines, read their reports, and re-fold the logic into module mechanics

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** the maintainer names competitor parity as a minor's zone, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium · **Status** open — **a minor, parked** · *before parking:* open — **round 1's two surveys filed 2026-09-13 and their findings
routed; round 2's roster is below, searched for rather than named** · **Owner** format (the survey),
then whichever tier the findings land in ·
**Motivating case** the maintainer's direction, not a consumer report

**For longevitymap v2 (2026-11-03):** its axes 2, 3 and 5 are now numbered, as RM328, RM330 and RM324. See [the group](history/ROADMAP_0_8.md#longevitymap-v2--what-its-requirements-need-from-the-format-taken-into-08-as-a-priority-2026-11-03).

**Progress.** Both named competitors are now probed, one document each, and neither turned out to be
a competing *format*: [`probes/GENOMI_SURVEY.md`](probes/GENOMI_SURVEY.md) (genomi is a runtime; its
thirteen-record curated catalogue is a `variants.csv` in Python, and §8 ranks seven annotation gaps,
all priced as derived sidecars) and
[`probes/CLAWBIO_SURVEY.md`](probes/CLAWBIO_SURVEY.md) (ClawBio is 97 agent skills — 68 of them
`planned` — whose genotype-interpreting half carries four hand-curated variant tables inlined as
Python dicts and JSON). The two surveys overlap in almost nothing, which is itself the result: one
reaches for pathway, target–disease and regulatory content we do not carry, the other for the
per-variant clinical axes an ACMG engine reads.

**The ClawBio half's findings are filed, 2026-09-13** — a probe records and the tracker allocates, so
the numbers came from `.claude/rm-next.py` rather than the probe: **RM236** (`consequence`/`impact`,
and RM23's grain question with them), **RM237** (region-keyed ClinGen dosage), **RM238** (per-tissue
eQTL, open but parked on a consumer), **RM239** (fine-mapping posterior), **RM240** (land the
translated nutrition panel in the corpus) and **RM241** (`weighting` does not survive `reverse`). The
sixth finding was not filed as a new item because it is not one: warfarin's multi-gene call is
[RM28](#rm28--meta-conclusions-the-predicate-half)'s surviving *pairing across subjects* clause, and
it went in there as that entry's **second corpus entry**. The genomi half's seven ranked candidates
are recorded in its own § 8 and are not filed here.

**What it is.** A survey of the consumer-genomics competitors, with two named first — **Calwbio** and
**genomi** — done the way PUBMIND_ASSESSMENT was done and not the way a feature comparison is: run
their pipelines end to end on real input, obtain the reports they produce, and read the logic *back*
out of the reports — which annotations they join, at what grain, which rules turn a genotype into a
sentence, and where a number comes from. Then re-fold what survives into the module mechanics here:
a table kind, a bounded rule, a vocabulary member, or a use case in USE_CASES.md that names the gap.

**What it is not.** Not a marketing comparison and not a licence to copy a rule: a competitor's
inference is evidence about what a report *needs*, and the charter's non-goals still hold — no
gene–disease inference in the format, annotation tables only. Where a competitor's logic is an
inference, the outcome here is the *table that would let a consumer make it*, never the inference.

**Method, so it can be repeated.** One document per competitor under `docs/probes/`, the shape of
PUBMIND_ASSESSMENT: what was run, on what input, what came back, what it competes with, what it
complements, and the adoption design if any. Real data, the tool turned on its own output
(`@adversarial-role`, `@probe-uniform-corpus`), and every claim about a competitor pinned to an
artifact obtained rather than a page read — the ClinPGx rounds showed a documented surface and the
real one disagreeing.

**Exit.** Each competitor's probe filed, and its findings either dissolved (already enabled), closed
additively (an RM with a motivating report in hand), or parked with the reason — the
USE_CASES → PROPOSAL loop, entered at the top.

**Round 2 — the candidate roster, built 2026-09-13.** Round 1's two competitors were named by the
maintainer; round 2's were **searched for**, and the search is the first half of the result. Method:
GitHub repository search over eight query shapes (personal genome interpretation, 23andMe raw data,
annotation modules, MCP + bioinformatics, nutrigenomics, pharmacogenomics, ACMG, PGS), sorted both by
stars and by recency, plus `awesome-genetics` (last pushed 2024-03) for the pre-agent generation.
Twenty-two repositories were then **skimmed** — not surveyed — against one question: *does it carry
hand-curated per-variant or per-gene rows a human wrote and committed, or does it fetch public
sources at query time?* That is the discriminator round 1 established: both genomi and ClawBio turned
out to be the second kind, and the curated fraction of each was tiny.

**Re-derive the search with:**

```bash
gh api -X GET search/repositories -f q='topic:personal-genomics' -f sort=updated -f per_page=15 \
  --jq '.items[] | "\(.full_name)\t\(.stargazers_count)\t\(.pushed_at[:7])\t\(.description)"'
```

varying `q` over the shapes above. **Nothing found in the 2026 crop has more than ten stars**, which
is itself a finding: the local-first personal-genomics field is a long tail of weekend projects, and
the established tools are older and narrower. Do not read the roster below as a competitive
landscape — it is a list of places to go looking for annotation *shapes*.

### The four that get a full survey

| # | Target | Pinned | Class | What its survey asks |
|---|---|---|---|---|
| 1 | [OakVar](https://github.com/rkimoakbioinformatics/oakvar) | `d4e8090df8`, 48★, licence NOASSERTION | a competing module format **with a store** | **A fresh peer read, not a migration post-mortem** — the maintainer's framing: *an OakVar module is in essence a plugin, arbitrary code, so it is a module plus half an annotator*. Its manifest (`<name>.yml`) declares `type` (annotator / postaggregator / reporter), `level`, `requires` (other modules), `input_columns`, and typed `output_columns` — a **column contract plus a dependency graph**, where ours is a row schema with neither. Ask what the column contract buys, what `requires` expresses that no module here can, and what is left of a module once the arbitrary code is removed. |
| 2 | SNPedia, via [snappy](https://github.com/zhaofengli/snappy) | `2d5255f`, 52★, BSD-2-Clause; SNPedia content CC BY-NC-SA 3.0 US | the corpus round 1 never had | The largest curated variant-trait corpus in existence: **106,603 SNP entries** frozen into `data/snps.json` from a MediaWiki XML dump, plus `genotypes.json` (per-genotype magnitude / good-bad / summary) and `genosets.json`. Survey **the corpus, not the SPA** — snappy is the extraction route that proves a static dump works, where `OSGenome` (146★) only crawls live. **Its terms are CC BY-NC-SA 3.0 US, established off three primary pages 2026-09-13, which makes it adoptable rather than not** — as an unsellable, share-alike, attributed module of its own. See [USE_CASES § 2e](USE_CASES.md#2e-republishing-a-licence-encumbered-third-party-corpus-as-modules-2026-09-13), now the maintainer's named use case for this format. |
| 3 | [BioMCP](https://github.com/genomoncology/biomcp) | `bb3a1d4ad7`, 630★, MIT | the agent-era tier done at scale | Thirteen times genomi's stars and the same architectural class. Ask the one question genomi could not answer at its size: **when an agent tool surface is the product, what does it end up needing to say about a variant that a table does not?** If the answer is "nothing", that closes the whole class and round 3 can skip it. |
| 4 | [Exomiser](https://github.com/exomiser/Exomiser) | `98f4e0b6f2`, 265★, AGPL-3.0 | phenotype-driven prioritization | The only established tool in the roster that **ships its annotation as a versioned data bundle** rather than fetching it — the closest existing thing to a compiled artifact. Ask what its bundle contains, how it is versioned, and how HPO term sets sit in it, given that [HPO ships no route here](ENRICHER.md) for licence reasons. |

### The three small ones worth a read after those

| Target | Pinned | Why |
|---|---|---|
| [dosedna](https://github.com/alejandro-publius/dosedna) | `530cfe7`, 2★, MIT | Hand-curated PGx over six genes, and the closest small analogue of our `haplotypes`/`diplotypes`/`pharm_variants` trio — plus a committed, provenance-stamped CPIC snapshot (`allele_definition` 39, `diplotype_phenotype` 666, `recommendations` 1,180). |
| [dna-engine](https://github.com/ShadowfetchLinux/dna-engine) | `5791bb3`, 0★, Apache-2.0 | **403 curated markers with the richest per-marker schema found anywhere**: `tier`, `effect`, `transferability`, `chips`, per-genotype label/impact/summary/detail/**actions**, and citations as `(pmid, note)` pairs. Also a deliberate non-interpretive posture — it refuses to translate genotype into phenotype, and says why. |
| [allelix](https://github.com/allelix/allelix) | `4b56bbe`, 30★, AGPL-3.0 | Carries no corpus, and is here anyway: **38 ADRs documenting source-precedence and suppression rules** (PharmGKB non-finding suppression, somatic-on-germline suppression, a GWAS odds-ratio magnitude modifier). Competing-source arbitration is `authority_precedence`'s problem, and this is the only project found that wrote its reasoning down. |
| [Custom-Personal-Genome-Interpretation](https://github.com/dianguan0105/Custom-Personal-Genome-Interpretation) | `15fe28a`, 0★, MIT | Two authored tables: 98 rsIDs carrying **GRCh37 and GRCh38 coordinates side by side on one row** plus population-split MAF, and **540 PRS weights transcribed out of a paper's supplementary table** — see [RM16](#rm16--authored-prs-weights-a-scoring-file-not-a-manifest). |

### What the skim already found — five axes, each sighted independently more than once

**This is the part that did not need a survey.** Convergence across unrelated projects is the
`@probe-uniform-corpus` heuristic firing: when three people who have never met each add the same
field, the field is answering a real question.

1. **Which genotyping arrays can call this variant** — three sightings: dosedna's `array_callable` + free-text `coverage_note` per gene, dna-engine's `chips` per marker, and `MrOrtiz/dna-annotator`'s measured-vs-imputed tiering per source array (it refuses to let an imputed call outvote a measured one). **We have nothing.** `requires_callable` / `callable_from` / `min_quality` ask whether the *consumer's own VCF* saw the position; this asks which *platforms in the world* interrogate it, which is a fact about the variant and therefore annotation. Note the per-gene / per-variant scope split, which is the shape [that already cost 39 variants once](ROADMAP_HISTORY.md).

   **A fourth sighting, and the first with a source and a measurement: S111 (just-module-creator,
   2026-09-24).** `just-prs` already holds the Illumina GSA v3 backbone that 23andMe v5, AncestryDNA v2,
   MyHeritage and FTDNA v2 share, as typed positions on both builds (648,379), plus a 1000G LD-proxy
   table. Measured over 16 real modules' `resolution.csv`: 336 of 965 positions typed (35%). The GWAS
   modules came out near 22% and the PGx panels at 51%, and lifting to GRCh37 lost one position. The
   report asks for a *module-level* expected match rate. Recorded here rather than as an `RMn` because
   it is this axis with a candidate source, and three things a design would have to settle came up in
   the reply ([CONSUMER_SUGGESTIONS_HISTORY § S111](CONSUMER_SUGGESTIONS_HISTORY.md)):
   **(a)** the fact is per variant (*which platforms interrogate this position*), and the module figure
   is a manifest summary derived from it, the way the `literature` block summarizes
   `literature.csv`. The per-variant form is also what the reporter's other use, picking the typed one
   of two lead SNPs in LD, actually needs. **(b)** Counts, never a rate, with *typed*, *LD-proxyable*
   and *not position-matchable* kept apart. The proxy count describes a substitution the consumer's
   engine may or may not make, so it stays beside *typed* and is never added to it. *Position-only* goes
   in the field's name or description, since a position match says nothing about allele or strand.
   **(c)** The source is a snapshot lane, never an import of `just-prs`: the per-chip position sets
   published on the HF org with a `release.json`, walked through [CACHE_SURFACE.md](CACHE_SURFACE.md)'s
   checklist, and the GSA manifest's licence probed before it is republished
   (`@probe-the-real-file`, `@no-named-licence`).
2. **A per-variant claim's ancestry transferability** — three sightings: dna-engine's `transferability`, `Bluefinee/kaiseki`'s Japanese-cohort reconciliation, `drhudsonandrade/OmniGenis` recording discovery-cohort ancestry per GWAS association. We carry `PgsRow.training_ancestry` and `GwasEffectRow.ancestry`, both scoped to their own table; there is no way to say *this variants.csv row was established in one population*. **Numbered 2026-11-03 as [RM328](ROADMAP_HISTORY.md#rm328--no-study-row-can-name-the-ancestry-it-was-measured-in-so-european-only-evidence-is-a-hand-set-flag), for longevitymap v2.**
3. **Effect modified by a non-genetic factor** — two sightings, and genomi is the third: `sinhaankur/open-genome-atlas` splits each marker's evidence by `kind` (diet / lifestyle / geo), **each axis independently cited**; `drdaviddelorenzo/nutrigenomics` scopes its `weight` to a `nutrient_domain`; genomi's own caveat *"folate fortification status of the population modifies effect size"* is the same fact in prose. `CopyNumberRow`'s `modifier_gene` / `modifier_cn` is the precedent shape for a *genetic* modifier and there is no environmental one. Note that the second sighting also lands on `@weight-has-no-unit`: their `weight` at least names the domain it is a weight *in*. **Numbered 2026-11-03 as [RM330](ROADMAP_HISTORY.md#rm330--an-effect-measured-in-one-sex-one-smoking-stratum-or-one-genotype-has-no-row), for longevitymap v2.**
4. **Two sources disagreeing, as a recorded verdict** — three sightings: kaiseki's `DISCORDANCE_RATIO`, which **refuses to publish a consensus frequency** when cohorts disagree; `Gunshipz/genomine`'s cross-tool confidence/disagreement layer; allelix's ADRs. `clin_sig_concordance.csv` does exactly this for clinical significance and **only** for clinical significance — kaiseki does it for allele frequency, where `frequencies.csv` has per-population rows and no verdict.
5. **A hand-assigned salience separate from clinical severity** — two sightings: `alexlaverty/dna-health-report`'s `magnitude` 0–6 per genotype, and SNPedia's own `m` field carried through snappy. `VariantRow.priority` is the candidate analogue; whether "priority level override" means the same thing is a question for the survey, not an assumption. **Numbered 2026-11-03 as [RM324](ROADMAP_HISTORY.md#rm324--there-is-no-evidence-tier-column-so-the-axis-that-gates-visibility-is-a-flags-tiera-token), for longevitymap v2.**

**A sixth shape was seen and is already decided against, recorded so it is not re-raised.**
`dianguan0105/Custom-Personal-Genome-Interpretation` stores GRCh37 and GRCh38 coordinates *on the same
row*, so no liftover is needed at read time. That is the opposite of the rule here — `genome_build`
lives in the manifest and in no parquet column (`@build-in-manifest-only`), the build is injected at
load and never authored on a row (`@build-injected`), and a module is single-build by design with
`reference_examples/grch37_build` as the worked case. Their design buys convenience and pays for it
with two coordinates that can disagree and nothing able to notice. **Not a gap.** Worth one paragraph
in whichever survey reads them, and no more.

**And one that is not an axis but a corpus: [RM28](#rm28--meta-conclusions-the-predicate-half) has a third entry.** snappy's
`genosets.json` carries SNPedia's boolean-combinator DSL — `and(rs4988235(C;C), rs182549(C;C))`, with
genoset-of-genoset nesting for haplogroup trees. That is a third independent grammar for the same
thing after CIViC's molecular profiles (RM174) and ClawBio's guideline logic, and unlike those two it
is a **general-purpose** one written for consumer genetics rather than falling out of one domain.
Counting its operators and its nesting depth is worth doing whether or not the rest of snappy is read.

### Checked and skipped — recorded so round 3 does not re-search them

**Same class as genomi (fetch public sources at query time, no curated content):** `lagodinm/dna-health-report`,
`MrOrtiz/dna-annotator`, `Gunshipz/genomine`, `itsrudaynah/Modrik`, `techninja/asili`,
`drhudsonandrade/OmniGenis` (58k LOC and its own scripts say *"Nothing here is authored"*),
`mentatpsi/OSGenome` (146★, crawls SNPedia live and freezes nothing).
**Pipeline or converter, no interpretation:** `GeiserX/Personal-Genome-Pipeline` (10★),
`captainzonks/GeneGnome`.
**Curated but too thin or too stale to teach anything:** `Michael-Sebero/Genetic-Trait-Detector`
(245 rows, one 432-line file, last pushed 2025-03), `dev-kvt/GenomeUpload` (27 uncited rows inline in
JS, with an LLM writing the actual report).
**Curated only as a panel — a list of rsIDs with no fields on them:** `brandonsaldan/codex` (37★, 225
JSON files of bare rsID membership, all interpretation scraped live from SNPedia, dead since 2023).
**Documentation, not a tool:** `matbanik/agentic-genomics` (a setup guide wiring up three MCP servers
that live elsewhere).
**Not competitors, one line each:** the single-source MCP servers (`berntpopp/clinvar-link`,
`cyanheads/gnomad-genetics-mcp-server`, and our own `dna-seq/ensembl-mcp`) wrap one API and carry no
annotation; the general AI-science workbenches (ScienceClaw, aipoch/open-science, wisp-science, all
600–4,000★) are not genome tools; `WGLab/InterVar` (213★) is ACMG classification, which ClawBio's
half already covered, and its last commit is 2021.
**Commercial, no source:** Promethease (now MyHeritage), Genomelink, SelfDecode, Codegen, Nebula.
**RM188's method does not reach them** — a report can be bought and read, but no pipeline can be run
and nothing can be pinned, so a survey of one would be a marketing comparison, which § *What it is
not* forbids. Promethease is reachable **through SNPedia** instead, which is why row 2 is the corpus
and not the product.

### The agent-skill class is closed, and it cost one read

[`BioTender-max/awesome-bio-agent-skills`](https://github.com/BioTender-max/awesome-bio-agent-skills)
(178★) is a directory of AI agent skills for biomedical work. Enumerating the entries that interpret a
**human personal genome** — as opposed to answering "what does the literature say about gene X" — gives
**21**, and they cluster under four collections: `clawbio/` (six: `pharmgx-reporter`,
`nutrigx-advisor`, `gwas-prs`, `genome-compare`, `claw-ancestry-pca`, `clinical-variant-reporter`),
`openclaw/`, `omicsclaw/` and `bioskills/`. The rest are ACMG classification, PRS, and PGx under
different names.

**Round 1 already surveyed the representative of this class.** ClawBio's six skills are *in* this
directory, and [`CLAWBIO_SURVEY.md`](probes/CLAWBIO_SURVEY.md) read them end to end. Nothing in the
remaining fifteen is a different shape — they are the same fetch-and-render procedure over the same
public sources, and the directory itself is the evidence for that rather than an argument. **So the
agent-skill class is closed for round 2**, at the cost of one directory read rather than fifteen
surveys, and round 3 should not reopen it without a reason that is not "there are more of them now".

Two names in it are domains nothing here touches and neither survey raised: `chip-clonal-hematopoiesis-agent`
(somatic clonal haematopoiesis) and `prs-net-deep-learning-agent`. Neither is an annotation table, and
both are recorded only so the next reader knows they were seen.

**Security note, since the search surfaced it.** `Barrelsravennagrass984/Personal-Genome-Pipeline` is a
near-verbatim clone of `GeiserX/Personal-Genome-Pipeline` whose README is replaced with download bait
for a `.zip` committed inside the module tree. **Do not fetch or run it.** Recorded here because the
next person to run this search will find it in the same result set.

## RM237 — ClinGen dosage is gene-keyed, so a recurrent-CNV region has nowhere to be written

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** an author wants to write a recurrent-CNV region and cannot, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium · **Status** open — **a minor, parked** · *before parking:* open — **filed 2026-09-13 from [RM188](#rm188--the-competitor-survey--run-calwbios-and-genomis-pipelines-read-their-reports-and-re-fold-the-logic-into-module-mechanics)'s ClawBio half** ·
**Owner** enricher (the lane) + format (the model) · **Motivating case**
[`probes/CLAWBIO_SURVEY.md`](probes/CLAWBIO_SURVEY.md) § *dosage keyed on a region, not a gene*

`GeneMetricsRow` carries `haploinsufficiency` and `triplosensitivity`, keyed on a **gene symbol**, and
`enricher/clingen.py` fills them. ClinGen publishes four dosage lists — gene curation, **region
curation**, recurrent CNVs and ISCA regions — and `enricher/acmg.py`'s own probe note from 2026-08-03
records seeing all four on the FTP tree while reaching for one. The three unread ones are the half a
CNV classifier actually needs: ClawBio's `skills/cnv-acmg-classifier/data/curated_dosage_map.csv`
carries an `element_type` column precisely because two of its four demo rows are regions
(`22q11.2`, `chr22:18,900,000–21,500,000`, hi=3 ts=3), and its ClinGen/ACMG 2019 Section 1 scores off
them.

**A region is genuinely the subject, which is why this is not a widening of the existing table.** A
22q11.2 deletion is not a claim about any one gene in the interval; filing it under a gene symbol
would be a false attribution of the kind `@gene-map-is-another-sources-attribution` forbids. So the
shape is a **sibling sidecar** — `region_metrics.csv`, one row per `(chrom, start, end, name)` with
`haploinsufficiency`, `triplosensitivity` and ClinGen's curation id — rather than an `element_type`
discriminator on `gene_metrics.csv`. "One CSV = one concern" and `@sidecar-name-and-place` both push
apart here: a region row carries coordinates and a gene row carries a symbol, and a table holding both
would have half its key null on every row.

**Two things to settle before writing the pass**, and the second is the one a review will catch:

- **Terms.** ClinGen's dosage lists are believed unrestricted and that is *recalled, not probed*
  (`@no-named-licence`). Read the file and its SPDX id first.
- **Which `(source, layer)` row this claims.** `@write-the-sourcerow`'s second-surface clause says a
  second surface of an already-declared source may not claim the lane's existing row. Whether region
  curation is a second surface of `clingen` or the same lane is undecided, and it decides the
  `SourceRow` key.

**Related** RM188, `@write-the-sourcerow`, `@gene-map-is-another-sources-attribution`.

## RM240 — the ClawBio nutrition panel compiles, and the corpus should carry it

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** the corpus is asked for a nutrigenomics example, or RM188 unparks, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** low · **Status** open — **a minor, parked** · *before parking:* open — **filed 2026-09-13 from [RM188](#rm188--the-competitor-survey--run-calwbios-and-genomis-pipelines-read-their-reports-and-re-fold-the-logic-into-module-mechanics)'s
ClawBio half; the translation is run, the landing is not** · **Owner** format (the corpus) ·
**Motivating case** [`probes/CLAWBIO_SURVEY.md`](probes/CLAWBIO_SURVEY.md) § *The translation, run*

The survey's headline claim — a competitor's inlined panel is a module written in the wrong language —
was run rather than asserted. `skills/nutrigx/data/snp_panel.json` at `1fcecb7e` (28 SNPs) translated
field-for-field into a spec, `validate` green, `compile` producing 84 weight rows over 28 variants, 24
genes and 12 categories, and `compile → reverse → compile` reproducing `content_signature` exactly.
**Land it as `reference_examples/nutrigenomics_panel/`**, which is `@probe-becomes-example` and is the
only form in which the claim stays true as the code moves.

**What it broke on the way, and the README has to say all of it:**

- **`state` is required and `direction` is not.** 84 rows refused for omitting the *superseded*
  column while carrying the modern one. Already in the [1.0-cleanup tracker](ROADMAP.md#variantrowstate)
  with the right reason (P8 forbids demoting a required field inside a major, so the demotion and the
  deprecation land together at 1.0). What the run adds is that this is the **first** error a
  first-time author meets, before anything about their data.
- **Their 28 `ref_allele` cells carry no coordinate**, and the schema refuses a bare `ref` — correctly,
  since an unanchored reference allele cannot be checked against a reference genome. The honest
  translation drops `ref` and keeps `effect_allele`.

**What the landing still needs**, none of it optional because the corpus walkers assert it: a
`resolution.csv` so `validate --strict` and `compile --strict` pass
(`test_reference_example_compiles_under_strict`), a `sources.csv` whose terms are read rather than
recalled — their `data_license` is blank and the repo is MIT, which is a licence for the *code*
(`@a-hosts-terms-are-not-its-contents-terms`) — a `verification.json` closure
(`test_every_reference_example_is_closed_and_its_closure_still_describes_it`), a README, and a section
in [REFERENCE_EXAMPLES.md](REFERENCE_EXAMPLES.md). Two enricher passes are worth running first because
they are what makes it the worked answer rather than a copy: `check-identifiers` (their panel names
`BCMO1`, a retired HGNC symbol) and `literature` over the 28 PMIDs.

**One observation for the README, not a repair.** Their panel weights `rs429358` and `rs7412` as two
independent additive rows in two different nutrient domains. Those two variants are the APOE ε pair,
which `reference_examples/apoe_epsilon/` models as a haplotype because the isoform is the joint state.
That is a claim about their curation, and it belongs in the README as a sentence.

**Related** RM188, RM92 (see RM241 — the `weighting` block this example is forced to write).

## RM164 — `heteroplasmy.csv` is a shipped table kind with no source behind it

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** its own gate below is met: a source of heteroplasmy calls, PacBio's pipeline output included if it carries one, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium · **Status** open — **a minor, parked** · *before parking:* open — **PARKED to 0.8, decided 2026-09-01**, moved into this file
**2026-09-11** · **Owner** enricher · **Motivating case** the 2026-09-01 source-adoption round

**Decided 2026-09-01 with the maintainer: parks, on the measured negative below.** The candidate field
anyone has named is MITOMAP and the population callsets it re-hosts, and none of them publishes the
axis the kind binds; that is a fact about what exists, not about how hard anyone looked, which is what
makes the deferral honest rather than indefinite. It stays **open and visible** rather than closed,
because a kind with a one-module corpus is exactly what `@probe-uniform-corpus` says to keep in view —
and if a source that bands heteroplasmy by tissue appears, this entry is where it is checked against.
**Reopen it with a source, never with an argument.** The spin-off it noticed is now
[RM171](ROADMAP_HISTORY.md#rm171--mitomaps-curated-mtdna-tables-adopted-as-the-increment-they-carry-over-clinvar).

**Probed and drafted in [PROPOSAL_0_7_PT2](proposals/PROPOSAL_0_7_PT2.md#rm164--heteroplasmycsv-is-a-shipped-table-kind-with-no-source-behind-it) on 2026-09-01 — proposed PARKS to 0.8; the maintainer pass took it as proposed.** **Answered by reading the source, after the maintainer supplied the 2026-08-24 `pg_dump` (61 MB, 95 tables).** MITOMAP is **reachable** — plain `curl` gets the dump at `mitomap.org/downloads/`, HTTP 206 with ranges; the Cloudflare challenge is on the *web* surface only, and two earlier readings of this entry (a "refusal", then "unreachable by the machinery") were both a 403 from a path that was not the data path. **The axis answer is a measured no.** The schema has **exactly one `tissue` column**, on `mitomap.unpublished` — per-patient submissions beside `sample_id` and `ethnicity`, i.e. sample data this format does not carry. `mitomap.mmutation` is **602 rows** whose `homo`/`hetero` are *presence flags* (`+` 286/270, `-` 216/238, `nr` 90/89, plus `.`/`na`/NULL), with no threshold, no band and no tissue — the only levels in the table are two rows where a percentage was typed into a flag column. The only heteroplasmy numbers anywhere are re-hosted blood-cohort data (`mitomap.gnomad` 18,164 rows, `mitomap.helix` 14,104), where `max_observed_heteroplasmy` is a cohort observation, not a clinical threshold. So `HeteroplasmyRow`'s binding columns have **no source-side value in MITOMAP**. Terms are **unread**, not unestablishable — the dump carries no licence text in 6.7 M lines and the page a browser reaches was not opened. Parks, not closed. **Separately noticed and not part of this entry**: `mmutation` is a plausible mtDNA `variants.csv` source, blocked on `status` being 29 free-text strings rather than a vocabulary — its own item when taken.

**The measurement, taken over `_TABLE_KINDS` and the enricher's providers.** Every table kind is in
`DRAFTABLE` by construction, so *structurally* all nine are draftable. A **provider** exists for four:
`haplotypes`/`allele_function`/`diplotypes` (`pgx_draft` ← CPIC), `pharm_variants` (`clinpgx_draft` ←
ClinPGx), and `variants` (`clinvar_draft`, `civic_draft`, `pubmind_draft`). `heteroplasmy.csv`,
`repeat_alleles.csv`, `copynumbers.csv`, `pgs.csv` and `activity_phenotype.csv` have **none**, and no
enrichment pass reads them for a cross-check either. `enrich()` does resolve heteroplasmy rows — it is
the third table that can ask, and the one that keys *with* `alts` — but resolution is not a source.

The corpus behind the kind is one module: `reference_examples/mt_heteroplasmy`, two MT-TL1 variants of
one gene, hand-authored from the literature. That is the `@probe-uniform-corpus` shape exactly — the
schema generalized from a single case, and nothing since has taken a second one.

MITOMAP is the canonical mtDNA variant table and the obvious candidate. **Two things must be
established before that is a plan, and neither is:**

1. **The terms.** MITOMAP is not CC0, and this entry states nothing further about its licence.
   Whether it is expressible as a `SourceTerms` at all, and whether it lands as a **draft** source or
   only as a **check**, is decided by reading its published terms. RM153 is the standing reminder that
   a source's terms page can answer HTTP 200 with something that is not terms, and that the honest
   record of an unestablished axis is `None` (`@no-named-licence`).
2. **Whether it carries the axis at all.** `HeteroplasmyRow` binds a *level band* per
   `(gene, reference_sequence, tissue, variant_key)`. A per-variant pathogenicity table with no tissue
   and no threshold fills the identity columns and none of the binding ones — it would draft rows that
   say nothing the kind exists to say. Probe the real file and name the table probed
   (`@probe-the-real-file`, `@probe-names-the-table`); a negative here is as useful as a positive and
   closes the item cleanly rather than leaving it open forever.

**Related** RM165 (the same shape on the other uncovered binning kind), RM171 (the spin-off),
`@probe-uniform-corpus`.

## RM122 — the measure lookup is specified and nothing anywhere implements it

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** its own gate below is met: a caller of the measure lookup (ask just-dna-lite first, as the gate audit says), when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium · **Status** open — **a minor, parked** · *before parking:* **parked on demand, moved here 2026-08-21** — additive and
minor-legal whenever it is wanted; what it waits on is a caller, not a decision · **Owner** format ·
**Motivating case** S58 (just-module-creator, in CONSUMER_SUGGESTIONS_HISTORY.md)

**The specification half shipped; this is the part that was not asked for and might still be right.**
S58 reported that the four binning kinds annotate nothing downstream and asked for either a normative
paragraph or an admission that the family is specified ahead of its consumers. Both are now in
[SCHEMAS.md § The measure lookup a conforming consumer implements](SCHEMAS.md#the-measure-lookup-a-conforming-consumer-implements--the-second-normative-obligation-06-s58),
and that closes the item they filed. What is filed here is the next question, which they did not ask:
whether the rule should also exist as a **public function** so that the first two consumers to
implement it cannot disagree.

**The argument for.** It is the shape S51/RM115 settled one layer down — a rule kept as prose is a rule
every reader re-derives, and the two derivations differ on exactly the cases that matter. Here those
cases are enumerable and sharp: the continuous shared endpoint, the float32 comparison, `unresolved`
versus no-match, and pleiotropy returning several rows rather than one. A consumer will get at least
one of the four wrong, and the failure is silent — a wrong bin renders as a confident phenotype.
`alleles.split_genotype` is the precedent: the *reader* half of RM81 shipped as one public leaf every
tier calls, while the retype waits for a major. It costs the format tier nothing — pure arithmetic over
loaded rows, pydantic-only, no dependency moves.

**The argument against, and it is why this is open rather than done.** There is no consumer to check the
shape against, which is the same reason `measure_step` is not a column: a signature fixed against a
hypothesis fixes the wrong thing, and this one has real shape questions. Does it take rows or a table?
Does it return one row, or one per `trait_efo_id` (the honest answer, and the inconvenient one)? Does it
answer `None` for no-match, or a three-state result distinguishing *no match* from *unresolved selected*
— which is what the house algebra would demand and what a `None` return would collapse. Getting that
wrong ships a leaf whose first real user has to work around it, and P3 keeps it working forever.

**What would settle it:** one consumer implementing the lookup against the paragraph. Their questions
are the signature. Until then the paragraph is the contract and this stays filed — the same
wait-for-the-demand rule that governs `measure_step`, applied to a function instead of a column.

**Decided 2026-08-21: wait for demand, and the wait is the answer rather than a way of postponing
one.** The four shape questions are the reason — does the lookup take rows or a table, does it return
one row or one per `trait_efo_id` (the honest answer, and the inconvenient one), does it answer `None`
for no-match or a three-state result distinguishing *no match* from *unresolved selected*. There is
nobody to check any of those against, and P3 keeps a wrong leaf working forever. This is the same
wait-for-the-demand rule that keeps `measure_step` out of the schema, applied to a function.

**It moved out of the active roadmap because "undecided release" was the wrong bucket for it.** Nothing
about this is undecided; it is parked, which is what this file is for, and it sat under a heading that
made it read like an unmade call. **The settling event is specific**: one consumer implementing the
lookup against the paragraph in [SCHEMAS.md](SCHEMAS.md#the-measure-lookup-a-conforming-consumer-implements--the-second-normative-obligation-06-s58).
Their questions are the signature — file it back in the active roadmap when they arrive, not before.

## RM23 — Computational predictor scores as a table

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** its own gate below is met: the acquisition measurement and the per-transcript decision, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium · **Status** open — **a minor, parked** · *before parking:* deferred — **considered for 0.6 on 2026-08-13 and held**, on the two
blockers unchanged · **Owner** format (schema + compiler) + enricher · **Motivating case** pathogenicity
triage; splice-impact panels

`predictions.csv` — the groundwork every predictor source needs, built **once**: one row per
`(variant, predictor, score_kind)` with `score`, `dataset`, `source`, and an optional `transcript`.
**Long-form, not wide, is the load-bearing choice** — SpliceAI is four deltas plus positions, CADD is
one number, AlphaMissense is one plus a class, so wide columns would make every new predictor a schema
bump while long form makes it *data*. A predictor score is the same class of object as an allele
frequency or a LOEUF (a per-variant number from a named dataset, no measurement), so the 0.5 sidecar
precedent covers it.

**Grain settled by RM236 (0.8, shipped 2026-11-04 on `0.8`).** `consequences.csv` is keyed
`(variant_key, transcript)` with Open Targets' transcript set (one canonical transcript per nearby gene);
`predictions.csv`'s optional `transcript` takes the same grain when this is built, so the two never give
two answers to "which transcript" (RM236's recommendation, one question asked once).

**Why it is still deferred, after the 0.6 review.** Neither blocker is code, and neither has moved:

- **Grain.** SpliceAI scores are per-transcript, and there is no settled way to name the four splice
  deltas without inventing a predictor-specific column set — which is the exact thing long form exists
  to avoid. Whether a per-transcript score is one row each or a picked representative is undecided.
- **Acquisition.** Precomputed splice scores need the *masked vs raw* file sizes measured and the Broad
  lookup API's terms read. This is the same measure-first question that correctly parked the frequency
  snapshot, and skipping it is how a shape gets fixed against a guess.

Unlike the two derived tables 0.6 does build (RM24, RM25), this one is a **full-cost authored table**
under the 2026-08-13 charter amendment, so the bar is higher rather than lower.

**Licensing is solved, not blocking — do not re-raise it as the reason.** SpliceAI/Pangolin, dbNSFP,
AlphaMissense, REVEL, CADD and PrimateAI are all non-commercial or academic-only, and `licensing.csv`
plus the compile gate already confine that to the modules that use them, while phyloP/phastCons/GERP
(UCSC, free, queryable per-range rather than a bulk download) keep a module sellable.

**What would unpark it:** the acquisition measurement done, and a decision on per-transcript grain.
That is a research task, not a schema task, and it commits nothing.

## RM16 — Authored PRS weights (a scoring file, not a manifest)

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** the shape question below is answered: how the weights combine, what reference distribution a score is stated against, and whether a percentile travels with it. That needs nothing built; the PGS Catalog's scoring files and the transcribed table below are enough to try it. The old gate, "a real consumer", was circular (the gate audit), and this restates it. Or when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium-large (on demand) · **Status** open — **a minor, parked** · *before parking:* deferred — **considered for 0.6 on 2026-08-13 and
held; parked on *shape* rather than on demand since 2026-09-13, and its unpark condition needs
restating** · **Owner** format (schema + compiler) · **Motivating case** authored-weight PRS modules

0.4 shipped `pgs.csv` as a *manifest of PGS Catalog IDs* with the ancestry-validity fields — not
authored per-variant weights. `just-prs` resolves a `PGSxxxxxx` id to a harmonized scoring file and
scores each id itself, so inlined weights would be **dead data**; and a PRS is a
Z/percentile-in-reference, a shape the format does not bin.

What is deferred is a distinct, digest-bearing `effect_allele` + `effect_weight` scoring table, for the
case where a module must ship weights the PGS Catalog does not host (a score published only in a
paper's supplementary table).

**Why it is still deferred.** It is **not derivable** — nobody can fetch weights that exist only in an
appendix — so it is a **full-cost authored table**. And the one thing that would validate its shape, a
real consumer combining authored weights into a score, does not exist. A score's shape (how weights
combine, what the reference distribution is, whether a percentile travels with it) is exactly what a
first real case would dictate, so fixing it now spends a one-way door on a guess.

**What would unpark it:** a real consumer. See [PROPOSAL_0_5.md](proposals/PROPOSAL_0_5.md) D1.

**This entry and [RM28](#rm28--meta-conclusions-the-predicate-half) are one axis at two operators
(maintainer, 2026-09-13), and they should be decided together rather than merged.** Both ask the same
question — *how does a conclusion get derived from more than one variant row, and where does the
combining rule live?* — and the format already answers it once:

| Combiner | Where the rule lives | Status |
|---|---|---|
| **Enumerative** — write out each combination | in the table: a `diplotypes.csv` row *is* the combination | **shipped**, `reference_examples/apoe_epsilon` |
| **Boolean** — a predicate over genotypes | nowhere: the table would hold terms, something else the operator | **RM28**, parked on a corpus |
| **Weighted sum** — terms plus coefficients | nowhere: the table would hold weights, the consumer the arithmetic | **this entry**, parked on shape |

Three facts follow from the table and none of them from either entry alone. **The enumerative answer
is why both are parked and neither is urgent** — it covers the small-arity cases, which is most of
them, so any argument for a new combiner has to beat it rather than merely want one. **Both
non-shipped rows split the same way against the data-agnostic goal**: the module carries terms, the
consumer does the combining, so neither is a licence to put an evaluator in the compiler. And **one
corpus supplies evidence for both** — SNPedia has genosets *and* per-genotype magnitudes, which is why
one survey touched both entries on one day.

**They stay separate items.** The outputs differ in kind — RM28's is a categorical conclusion, this
one's is a number that means nothing without a reference distribution — and RM28 was already halved
once on 2026-08-13 for being too broad, so merging would make the smaller hostage to the larger. What
they share is a **precondition**, not a design: whoever opens either should read both, and the *where
does the combining rule live* decision should be taken once rather than twice.

**The hypothesised case now has an instance in the wild (2026-09-13), and it does not unpark this.**
From [RM188](#rm188--the-competitor-survey--run-calwbios-and-genomis-pipelines-read-their-reports-and-re-fold-the-logic-into-module-mechanics)'s
round-2 skim: [`dianguan0105/Custom-Personal-Genome-Interpretation`](https://github.com/dianguan0105/Custom-Personal-Genome-Interpretation)
(`15fe28a`) ships `metaprs_weights.tsv` — **540 variants transcribed by hand out of a European Heart
Journal 2022 supplementary Table S3**, with `rsid`, `effect_allele`, `other_allele`, `weight`, `maf`
and `traits`. That is this entry's motivating sentence — *"a score published only in a paper's
supplementary table"* — with a real file behind it instead of a hypothesis, and the column set they
arrived at independently is close to the one deferred here.

**The first reading of that was wrong, and the maintainer corrected it the same day.** It was written
here as *the wrong half of the evidence* — the unpark condition is a real consumer, a competitor
transcribing a table is a producer, so nothing moves. **That dichotomy does not hold, and the entry's
own gate is what has to give.**

**An author with a corpus in hand is demand, and for a format it is the demand that matters.** People
reach for familiar shapes: somebody who already has a scoring table, or a set of genosets, adopts a
format when the format can hold what they already have, and declines it when it cannot. That makes
*"can I bring this in"* a consumer question in the sense that decides whether a format gets used at
all — a narrower reading, where a consumer is a downstream tool that reads authored weights and
scores them, gates this entry on the one party who cannot appear until after the table exists.
**Written as it stands, the unpark condition cannot be met by anything except a tool built against a
table this entry is refusing to build.** That is a gate on its own output, and it should be restated
when this entry is next opened for a decision — not silently, and not here, since restating a parking
condition is a change to the item rather than a note on it.

**What survives the correction, and it is the half that was always load-bearing.** The demand
question is answered — somebody did the typing, and SNPedia's magnitude-and-genoset corpus is the same
argument at a hundred thousand rows. The **shape** question is not: how the weights combine, what
reference distribution the score is stated against, and whether a percentile travels with it are still
unanswered, and a transcribed table shows the columns without showing the semantics. The one-way door
is the shape, never the demand, so what this instance does is **move the entry from parked-on-demand to
parked-on-shape** — a smaller and much more answerable place to be parked.

**Register cross-reference (2026-09-27).** [RM302](ROADMAP_HISTORY.md#rm302--one-conclusion-serves-every-place-a-report-shows-it-a-table-cell-a-details-card-and-an-explanatory-mode-want-different-wordings)
gives `conclusion` optional lay and concise wordings, two columns by default. If this item lands a
separate meta-conclusion table, the maintainer's steer is that the registers may live there instead,
so the two are decided together.

**A real consumer with a model in hand (2026-12-14, S198 → [RM542](ROADMAP_HISTORY.md#rm542--a-module-cannot-carry-a-multi-snp-prediction-model-intercepts-per-allele-weights-a-link-so-irisplex-has-no-home)).** just-dna-curation asks to carry IrisPlex, a published model with per-outcome intercepts and per-allele
weights combined through a logistic link, and just-dna-lite would evaluate it. That is a consumer combining authored
weights, this entry's unpark condition, but its shape is not this entry's: the output is a probability per class,
with no reference distribution and no percentile. It is filed as its own item, and whether this one unparks,
merges into it or stays apart is the pm's call. Status and parking text above are unchanged.

**The pm's call (2026-12-14): stays parked, gate unchanged, decided together with RM542 and never merged into it.**
RM542 answers none of the three shape questions in this entry's live gate (2026-11-05): a calibrated model has no
reference distribution and no percentile. Its design must leave this entry an additive path into the same table, so
the format never gets two weighted-term table kinds. The reasoning is under
[RM542](ROADMAP_HISTORY.md#rm542--a-module-cannot-carry-a-multi-snp-prediction-model-intercepts-per-allele-weights-a-link-so-irisplex-has-no-home).

## RM68 — a drafting provider on a non-GRCh38 module: refuse, or strip to the rsID

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** its own gate below is met: an author with a non-GRCh38 module says which outcome they wanted, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium (high before the warning shipped) · **Status** open — **a minor, parked** · *before parking:* the warning shipped in 0.6
(`enrich.source_build_mismatch`); **what the providers should do instead is deferred here** · **Owner**
enricher (the three drafting providers) · **Found by** dogfooding on 2026-08-13,
`reference_examples/cyp2c9_warfarin_grch37/`

### What was observed

`draft`, `draft-panel` and `draft-clinpgx` all take a `spec_dir`, and until the 0.6 dogfooding round
none of them read `genome_build`. `enrich.spec_genome_build` — written one release earlier for the bug
where the guard existed and the value never arrived — had **exactly one caller**. Every source these
providers read serves GRCh38: CPIC's `allele_definitions`, the ClinVar snapshot, the ClinPGx
annotations. So drafting CYP2C9 into a `genome_build: GRCh37` module writes `10,94942290` for
`rs1799853`, whose GRCh37 position is `96702047` — a different base 1.76 Mb away — and nothing anywhere
said a word.

Nothing downstream catches it. A coordinate is legal on either assembly; it is simply a different place.
What the online diagnosis reaches is now measured rather than asserted: of the module's two GRCh37 rows
declared as GRCh38, `grch37.diagnose_wrong_build` caught one and the other minted
`ga4gh:VA.pgprki8YgzfOSV9Dpe1ccPX4uNdlyAvB` and recorded `resolved`, because GRCh38 happens to carry the
authored `ref` at that position too. That is the documented ~3-in-4 sensitivity, so *"the compiler
catches wrong-build coordinates"* is not a reading anyone should take. Two of the three providers write
coordinates and can do this; `draft-clinpgx` writes none.

It hid because `test_pgx_draft.py`'s fixture declares `GRCh38`, and it is the only drafting test that
mentions a build at all.

**What shipped in the same session.** `enrich.source_build_mismatch`: each drafting command asks before
it writes and warns naming both builds, what a drafted coordinate will actually mean, and the two
remedies. The provider still writes the row, which is the enricher's standing shape for a disagreement
— report, never repair.

### The question

Report-and-still-write is the right *default*. What is undecided is whether a provider meeting a
non-GRCh38 module should go further: **refuse**, or **strip to the rsID** — writing the identity the
source does state without stating an assembly, which `derive_variant_key` prefers anyway.

**Refuse — wrong three ways.** It makes a GRCh37 module undraftable, so the author hand-authors instead,
and hand-authoring against a printed contract is where this format's most expensive documented failure
came from (the 0-vs-1-based `start` description shifted four whole modules by one base and passed every
offline gate, `--strict` included). It refuses a provider that cannot do the harm: `draft-clinpgx` writes
no coordinate, so a refusal keyed on the module's build stops a command whose entire output is
build-free. And it is the wrong granularity by the repo's own rule — *scaffolding refuses per file,
drafting refuses per row* — while a build mismatch is a property of the module, so a build-keyed refusal
is per **run**, which is the granularity that self-defuses into "this module cannot be drafted at all".

**Strip to the rsID — wrong, and worst on the rows that need it most.** It is tempting because the row's
identity does not move (`derive_variant_key` returns the rsID first) and an rsID names a variant without
naming an assembly. But CPIC's `sequence_location` publishes defining variants with a position and *no*
rsID — 18 in CYP2C9, 14 in TPMT, 4 in NUDT15 — and `HaplotypeRow` requires an rsID **or** chrom+start.
Stripping the coordinate there is not "write less", it is "drop the row", and it drops exactly the rows
the 0.5.1 `gene.chr` repair recovered after a year of being skipped. It also produces a row
indistinguishable from one the source had no coordinate for, so the author cannot tell a stripped row
from a bare one. Any *partial* strip is barred outright: a drafting provider fills identity whole or not
at all, and a lone `alts` on a position-only row makes `derive_variant_key` mint a `ga4gh:VA.…` instead
of `chrom:start:ref`, silently changing which variant the row is.

**Lift the coordinate over — refused, and RM48 already argues it.** RM48 is deliberately one-way and
reporting-only: a GRCh37 coordinate recovers an rs-number, and the rs-number is *reported*, never
filled, because filling it would make resolution verify a value against the service that produced it.
A liftover inside a drafting provider is that move with an extra assembly on it, and `chrom`/`start`
are both in `hints.REDUNDANCY_BEARING` for the same reason.

**A `--build` flag on the drafting commands — wrong twice.** A flag saying "write GRCh37" asks the
provider to convert, which is the liftover above. A flag saying "yes, I know" is a warning suppressor,
and the tier's standing rule is that `--offline` is the switch and a pass adds no second CLI flag.

**What would unblock it.** Either a real author with a non-GRCh38 module saying which of the two
outcomes they wanted, or **RM15**, which dissolves the premise: once identity is build-agnostic a
provider can write the coordinate under the build it came from, and there is nothing left to refuse or
strip. A behaviour fixed before RM15 lands is one RM15 would have to undo, which is the strongest single
argument for leaving this at a warning.

## RM266 — the phase-confusable diplotype-pair set is computed at compile and dropped: it reaches the artifact only as a capped warning string

**Unparked into 0.14, the pm (2026-12-23).** The shape: an optional `manifest.json` field keyed by gene, listing every group in full. Not a parquet: it is small, and a consumer reads it before it joins anything. The warning and its cap stay.

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** S116's reporter or another consumer asks for the phase-confusable pairs as data rather than as a warning, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** low · **Status** open — **a minor, decided: 0.14** (unparked by the pm 2026-12-23: the person's phase decision, D29, touches it; [VCF_PHASING](probes/VCF_PHASING.md) § 3) · **Owner** compiler
(`_cross_validate_diplotypes`) · **Motivating case** [S116](CONSUMER_SUGGESTIONS_HISTORY.md#s116--rm28-the-hfe-compound-het-vs-cis-case-is-a-meta-conclusion-a-consumer-can-name-but-not-resolve), note 2

**What was confirmed.** Reproduced by compiling `reference_examples/hfe_compound_het`: the
`diplotype_phase_ambiguous` warning fires and names the exact set S116 says the artifact cannot carry —
`HFE: 1 group(s) … e.g. C282Y/H63D, C282Y-H63D/wt`. So the compiler **already computes** the
phase-confusable pair set. `_cross_validate_diplotypes` (`compiler.py:3457`) groups a gene's diplotype
pairs by their phase-preserving definition signature and separates *indistinguishable at all* (identical
definitions, `diplotype_definitions_identical`) from *phase would decide* (`diplotype_phase_ambiguous`) —
which is precisely the distinction a caller reconstructs at query time. It is then flattened into a
warning string and capped at three examples (`_examples`), so a reader of the artifact who is not
running a caller cannot recover the set, and beyond three groups cannot see it at all.

**Why this is not RM28.** S116 frames note 2 as wanting an RM28 axis — an author *stating* "this pair
is distinguishable from that one only by phase." But the author does not need to state it and should
not: it is **derived** from `haplotypes` + `diplotypes`, and the compiler derives it today. This is
`@dont-discard-computed`, not a new authored surface — the fix is to stop discarding the structure, not
to add an axis. The general shape is the idea-book's § D3/§ D4 (warnings are `list[str]` with no code,
count or payload); RM266 is the specific case where the *payload* — the confusable groups, by name — is
the thing worth carrying, over and above D3's per-code count.

**The shape, filed not built.** A structured surface for the computed groups — a `manifest.json` field
keyed by gene, or a small optional parquet — so a downstream reader sees the confusable set without
re-deriving it. Additive (a new optional derived surface, P9 ≈ free-to-half), so **minor**; the open
question is manifest field versus parquet, and whether it subsumes or sits beside a general
`warnings_summary` (§ D3). Corpus, not code, decides urgency: this is `just-dna-lite`'s first caller and
it already re-derives the set successfully, so nothing is blocked.

## RM281 — the PGx lane reads one of ClinPGx's archives, and `clinicalVariants.zip` bears on a shipped table kind

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** an author drafting `pharm_variants.csv` needs a row `clinicalVariants.zip` carries and `summaryAnnotations.zip` does not, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** low · **Status** open — **a minor, parked** (a source adoption) · **Owner**
enricher (`clinpgx_build`, `clinpgx_draft`) · **Motivating case** RM166's *"It wants its own number"*,
unfiled until the 2026-09-27 postmortem sweep (P9) · *related* RM166, RM173, RM175

RM166 noticed that ClinPGx publishes at least twelve archives while the lane builds from one
(`summaryAnnotations.zip` today, per RM173). `clinicalVariants.zip` is the one that bears on a shipped
kind: about 5,190 rows of `pharm_variants.csv` territory. Its `type` is a six-member base vocabulary
that **comma-combines**, so an adoption has to normalize the *combination*, not the token
(`@one-normalizer-two-spellings`).

**Confirmed on 2026-09-27.** No module in `enricher/` names `clinicalVariants`. The lane's builder
reads `summaryAnnotations.zip` and refuses the retired `clinicalAnnotations.zip` (RM173), and the
`drug_labels` lane is separate.

**Why a minor.** Adopting it is a new drafting route, or new columns in a published snapshot. It is
also the same terms as the rest of the lane (CC BY-SA, no sale), so it widens nothing on the licence
axis. That half is RM282.

## RM282 — the PGx lane has one licence class, CC BY-SA with no sale, and nothing looks for a source outside it

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** someone runs the survey its own gate below describes, which needs nothing built, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** low · **Status** open — **a minor, parked** · parked on a survey chosen for
terms first, and the class is settled by what it finds · **Owner** enricher (source adoption) · **Motivating case** RM166's *"it
wants its own entry"* (also PROPOSAL_0_7_PT2 § the decision), unfiled until the 2026-09-27 postmortem
sweep (P9) · *related* RM166, RM281, `@pgx-research-only`

RM166 closed its FDA half measured: *"the lane does not gain a member outside its licence class by
this route, and the direct route cannot supply one either"*. It then said that if licence
diversification for the PGx lane still matters (*"it plausibly does, since it is a single point of
failure on the axis the format gates on"*), it wants its own entry, with candidates chosen for their
terms first. No entry was written.

**What is true today.** ClinPGx, CPIC and PharmVar are all CC BY-SA with no sale
(`@pgx-research-only`), and the compile gate (`@gate-is-data-driven`) refuses a commercial declared use
on every module drafted from them. A commercial author has no PGx source at all.

**The gate, and why it is satisfiable now.** A survey of PGx sources ranked by terms before content.
Anyone can do it today and it needs nothing built. If it finds a candidate, adopting it is a normal
source adoption (a minor). If it finds none, this closes as measured, with the survey as the record.

## RM284 — a skip is a fact about the run, and `verification.json` has no run-level place to keep one

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** a reader reports needing to know, from `verification.json` alone, that a run could not reach a source, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** low · **Status** open — **a minor, parked** · **Owner** format (the
verification document) + enricher (the writer) · **Motivating case** RM72's *"a run-level fact needs a
run-level place, which is a separate question and was not opened"* (decided in 0.6 PT2), found unfiled
by the 2026-09-27 postmortem sweep (P11) · *related* RM72

RM72 decided the merge rule for `verification.json`: newest wins between two records of the same
disposition, and a skip does not displace an answer while the earlier record still binds the authored
bytes (`existing_still_binds`). The design half it answered and set aside is this one. A reader may
legitimately want to know that *today's* enrichment could not reach a source, and under the shipped
rule that fact is dropped: the older `ran` record is what stays.

**Confirmed on 2026-09-27.** No open item names a run-level skip record, and `verification.json`
remains a per-check document.

**Why a minor.** A run-level record is a new field or block in a published document, whatever shape it
takes. The shape question is where it lives: in `verification.json` beside the per-check records, or
in the run's own output (`EnrichmentResult`), which RM272 is already widening on the `0.8` branch.

## RM287 — ClinGen's dosage pass is a live download with no snapshot lane, so an offline deployment never runs it

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** an offline deployment reports a dosage pass that never ran, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** low · **Status** open — **a minor, parked** (a new cache lane) · **Owner**
enricher (`clingen`, `CACHE_LANES`) · **Motivating case** RM39's *"Not done, and it was asked for
explicitly: a ClinGen snapshot"*, never filed, found by the 2026-09-27 postmortem sweep (P14) ·
*related* RM39, RM38, `@gated-source-caches`

RM39 gave the ClinGen dosage pass an `offline` flag and a `skipped_offline` state, so an offline run
says it did not ask. It left the snapshot the reporter asked for explicitly, calling it *"RM38's family
and a much bigger question"*. Nothing filed it.

**Confirmed on 2026-09-27.** `CACHE_LANES` has fifteen lanes and none is ClinGen. `clingen.py` still
fetches the gene-curation list live and skips under `--offline`. Every other pass in the family reads
a snapshot, so an offline deployment gets every answer but this one.

**What building it owes.** A lane, so `docs/CACHE_SURFACE.md`'s checklist applies line by line
(three stages, each absent one with its reason as a field, `repro_out` default, parents). ClinGen's
terms have to be recorded as a `SourceRow` before the lane can be published. A new lane is new public
surface, so this is a minor.

## RM296 — a PRS has no condition → conclusion table, so `pgs.csv` only restates what the PGS Catalog already publishes

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** an author writes a PRS module that needs a score → conclusion band, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium · **Status** open — **a minor, parked** (a new optional binning kind) ·
**Owner** format (schema) + compiler · **Motivating case** the maintainer, 2026-09-27: *"modules are
condition → conclusion by design; just listing PGS is a bit tautological, they have own EFOs"* ·
*related* RM16, RM47, RM289, RM163

**What is missing.** Every other kind a module carries maps a measured condition to an authored
conclusion: a genotype to a `conclusion`, an activity score to a metabolizer phenotype, a repeat count
or a copy number or a heteroplasmy fraction to a band. `pgs.csv` maps nothing. Its row is an accession,
the trait's EFO ids, ancestry and a research tier, all of which the PGS Catalog already publishes per
score. A module cannot say *"above the 95th percentile of PGS000018 in a matched reference: elevated
CAD risk relative to that reference"*, which is the sentence a PRS module exists to carry.

**Why the refusal it replaces was a choice, not a constraint.** `pgs.py`'s docstring says a PRS yields a
Z or percentile within a matched reference distribution, *"which the format does not bin"*. Binning
one is the `activity_phenotype.csv` shape: the consumer computes the number and the module bins it, so
the data-agnostic line (no measured value in a module) holds exactly as it does there. Nothing in the
charter forbids it. A new optional table is minor-legal (P3, P8) and costs the full authored price
(P9).

**The shape, as a starting point.** A `MeasureBinRow` subclass keyed on `pgs_id` (joining `pgs.csv`,
which becomes the declaration the bins hang on rather than the whole module). It inherits bounds,
`measure_tiling`, the `unresolved` no-call sentinel and bin-level `pmid` (RM47).

**What has to be designed, and it is the part that stops this being a tautology too.**

- **The measure's unit and frame are part of the claim.** A percentile and a Z are different axes, and
  either is meaningful only against a named reference distribution. A bin has to say which
  (`measure_unit`, and a reference identifier), or a band means nothing.
- **Ancestry mismatch withholds.** A sample outside the bin's reference or `training_ancestry` gets
  *unknown*, never the band (the house tri-state). The same applies below `match_rate_floor`, which is
  what `unresolved` is for.
- **`research_tier` constrains the conclusion.** A `research_only` score supports only relative
  statements (*"higher than N% of the reference"*). An absolute-risk band needs `calibrated`. Whether
  that is a check or a documented rule is open.
- **Continuous tiling** is the natural default for a percentile or a Z (`@measure-tiling`).

RM16 (authored weights) is a different question and this does not depend on it. When this ships,
`pgs.py`'s docstring, TABLES.md § `pgs.csv` and ROADMAP_0_8 § RM16's *"a shape the format does not
bin"* all change with it.

### RM297 — the ClinPGx currency check compares a row against an annotation it never cited

✅ **Shipped 2026-09-28 on `main`, uncut — a patch.** The entry is in
[ROADMAP_HISTORY.md](ROADMAP_HISTORY.md#rm297--the-clinpgx-currency-check-compares-a-row-against-an-annotation-it-never-cited).
This heading stays only because S122's reply links here, and replies are the triage seat's to
retarget; delete it in the same commit that moves that link. It is a `###` on purpose: a `## RMn` here
is an open item to the §4 counter (`test_triage_tools.py`), and this one is not open.

## RM298 — nothing records per row that a `pharm_variants.csv` row came from ClinPGx

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** the ClinPGx currency check withholds on a real mixed module whose operator needed the answer (RM297's warning is the interim), when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium · **Status** open — **a minor, parked** (a new optional authored
column) · **Owner** format (`PharmVariantRow`) + enricher (`clinpgx_draft`, `clinpgx`) · **Motivating
case** S122 via RM297, decided with the maintainer 2026-09-27: *"the mitigation is warning, not
blocking. Solution comes in minor"* · *related* RM297, `@source-vs-authority`, `@write-the-sourcerow`

**What is missing.** Provenance for this table is recorded per `(source, layer)` in `sources.csv`. A
module that mixes ClinPGx-drafted rows with rows a curator took from an article, CPIC or DPWG cannot
say which is which. So the ClinPGx currency check cannot tell a withdrawn ClinPGx annotation from a
row that never cited one, and RM297 has to withhold on both.

**The shape, as a starting point.** An optional per-row column naming the source whose accession
`annotation_id` is. `draft_pharm_variants` fills it, and a curator may set it or leave it empty. The
check then refuses under `strict` on an absent id only for rows that name ClinPGx, and withholds on the
rest. Empty stays the unknown arm, never "not ClinPGx".

**To design before building.**

- **The name and the vocabulary.** The value set is the `sources.csv` `source` column, so an
  undeclared name is a finding. Audit the name against the reserved namespace (P5).
- **Back-fill for published modules.** An existing drafted row has none. Whether `draft-clinpgx`
  fills it on a row it recognises as `already_present` is a merge-not-clobber question
  (`@draft-appends`: drafting appends and never mutates).
- **Whether other tables want it too.** The same gap exists wherever one table takes rows from
  several sources. Build it here first, on the table with the incident.

**Price and legality.** A new optional column is minor-legal (P3, P8) and costs the full authored
price (P9), because a curator has to learn it. That cost is why it waits for a minor and a case,
rather than shipping with RM297.

## RM306 — no exon structure anywhere in the tier, and AlphaGenome's gene attribution wants one

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** a real module's AlphaGenome rows need an exon-level gene attribution, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium · **Status** open — **a minor, parked** (a second table in the MANE
lane) · **Owner** enricher (`mane_build`, `gene_spans`) · **Motivating case**
[GKS_SURVEY.md](probes/GKS_SURVEY.md) §5, 2026-09-28; the maintainer's ask for gene/exon coordinate
mapping behind the AlphaGenome lane

**What exists.** `gene_spans.py` reads the MANE *summary* for one span per gene, and its docstring
fixes the rule: a span is a query hint, never an attribution. Nothing in the tier knows an exon.
`grep -ri exon` over the enricher finds only `civic_identities.py`.

**The measured options, lightest first.**

| Option | Size | Covers | Misses | Licence |
|---|---|---|---|---|
| **MANE Ensembl GTF**, a second file in the existing MANE lane | 8.6 MB gz; 19,437 transcripts, 204,815 exons, CDS and UTR rows, `exon_number`, versioned ENSG/ENST, RefSeq xref | exon boundaries and numbers for MANE Select + Plus Clinical | non-coding genes; non-MANE isoforms | NCBI policy, already `MANE_TERMS` |
| **GENCODE v46 basic GTF** | 29 MB gz | the exact annotation AlphaGenome used, all biotypes | MANE selection, unless joined by ENST | "open access", no named licence (`@no-named-licence`) |
| cool-seq-tool + UTA + SeqRepo | 309 MB install, a UTA Postgres service, 13.5 GB SeqRepo | any transcript version, c.↔g. with exon offsets | nothing AlphaGenome attribution needs | UTA is CC BY-SA 4.0 |

The third is refused on weight, not on merit. It needs a database service and a 13.5 GB store, which
conflicts with the tier's `--offline` provisioning and with "builder in polars, runtime in duckdb".

**Release skew to state, not hide.** MANE 1.5 corresponds to Ensembl 116, while AlphaGenome was
annotated with GENCODE v46 (Ensembl 112). An exon boundary that moved between the two releases
attributes differently in each. The lane records both release labels, and a lookup answers in MANE's
frame by default.

**Open questions.** Is MANE alone enough (1–1.5 days), or does non-coding coverage justify a GENCODE
v46 lane too (about one more day)? And the answering surface: `gene_exons(symbol)` next to
`gene_span`, or a position → (gene, transcript, exon) lookup. The attribution rule in `gene_spans.py`
constrains both: an exon lookup answers *where*, and AlphaGenome's own per-record gene remains the
attribution.

## RM238 — a per-tissue eQTL has no row, and `expression_effects.csv` is the wrong table to widen

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the pm's placement of 2026-11-04 (below). **Unparks when** its own gate below is met: someone who needs a per-tissue eQTL answer, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**0.9, decided 2026-11-04 by the pm seat, on the lead's build plan (PROPOSAL_0_8_PT2 §4 question 2).** The coloc input v2's effector confidence needs comes from Open Targets' `colocalisation` dataset, in RM333's lane under the same CC0 marking. So this per-tissue GTEx table goes back to waiting on a consumer: one lane and one licence instead of three sources, the maintainer's reduction rule.


**Severity** low · **Status** open — **a minor, parked** · *before parking:* open — **filed 2026-09-13 from [RM188](#rm188--the-competitor-survey--run-calwbios-and-genomis-pipelines-read-their-reports-and-re-fold-the-logic-into-module-mechanics)'s
ClawBio half; PARKED on a consumer, deliberately** · **Owner** enricher · **Motivating case**
[`probes/CLAWBIO_SURVEY.md`](probes/CLAWBIO_SURVEY.md) § *nine databases, and the two axes that come
back with no home*

**For longevitymap v2 (2026-11-03):** the cis-QTL colocalisation behind effector confidence E1/E2. See [the group](history/ROADMAP_0_8.md#longevitymap-v2--what-its-requirements-need-from-the-format-taken-into-08-as-a-priority-2026-11-03).

`clawbio.py run gwas --demo` on rs3798220 returns five cis-eQTLs **by named tissue** from GTEx and the
EBI eQTL Catalogue — `LPA` in Liver at β −0.82, in Adipose at −0.45, `SLC22A3` in Liver at +0.31.
Nothing here holds that. `expression_effects.csv` exists and is the wrong place: it is
AlphaGenome-shaped, one row per `(variant, gene)` **aggregating 371 tissue tracks** into
`tracks_agreeing`/`tracks_total`, and [`expression.py`](../schema/src/just_dna_format/expression.py)
argues at length that one row per track "is lossless and unreadable". A GTEx row is not a track — it
is a measured cis-eQTL in one named tissue with its own β and p, ~50 tissues rather than 371, and
**the tissue is the fact** rather than something to consensus over. Different grain, different source,
different terms. So: `eqtl_effects.csv`, one row per `(variant, gene, tissue, dataset)`, tissue as an
ontology term where the source gives one.

**This is filed open and parked, and the parking reason is a rule rather than a shortage of time.**
[USE_CASES § 7.2](USE_CASES.md#7-regulatory-effect--which-gene-a-non-coding-variant-moves-and-which-way-07)
closes with *"reopen this with a consumer, never with an argument"*, and a competitor rendering the
table is an argument. **Reopen it with somebody who needs the answer.** When that happens, the first
step is the acquisition measurement that correctly parked the frequency snapshot — what the GTEx and
eQTL Catalogue bulk artifacts weigh, and what their terms say (`@probe-the-real-file`).

**Related** RM188, RM194/RM200 (the AlphaGenome table this must not be folded into), USE_CASES § 7.2.

**A consumer who needs the answer, and declines this table (2026-12-14, S199 → [RM555](#rm555--no-cache-lane-holds-per-tissue-eqtl-effects-so-a-consumer-cannot-say-which-genes-expression-a-variant-moves)).**
just-dna-lite wants per-tissue eQTL effects read at report time from a lane, with no module table. The need this
entry waits on exists now; the shape it would build does not, so the entry stays parked and RM555 carries the lane.

## RM378 — errors carry no code, so a consumer grading a spec tells one refusal from another by its wording

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the pm's placement of 2026-11-05 (below). **Unparks when** a consumer needs to tell apart refusals that RM377's two phrases do not cover, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**The first condition was met on 2026-12-16 (S213, just-dna-registry), for the pm to place.** A host that validates before it
enriches cannot tell a bound PGS score whose terms are not fetched yet from any other error, and that refusal is in both
modes, outside RM377's two phrases. Its phrase is published since (COMPILER.md, *The refusal the PGS terms pass clears*), which
is what the reporter asked for until codes ship, so nothing waits on the placing.

**Unparked into the even minor after 0.12 (the pm, 2026-12-16).** The gate has now fired twice, for S129 and S213, both from one
consumer, and each time the answer was a phrase published by hand. A third would be the same. The interview's default for open
question 1 is one code for a row the model rejected, which keeps RM131's rule that a summary is never partial. Question 3 stays
as written.

**0.9, placed 2026-11-05 by the pm.** 0.8 is the work already built, the fixes already chosen and longevitymap v2, and "the rest goes to 0.9" (the maintainer, 2026-11-03). RM378 is new, its code vocabulary is permanent within the major once shipped, and it has two open design questions, so it is not added to a release at its cut. RM377 already gives the reporter the two phrases it needs today. The maintainer can still take it into 0.8.

**Severity** low · **Status** open — **a minor, the even minor after 0.12** (unparked by the pm 2026-12-16 on S213; placed by the pm on 2026-11-05; triage proposed 0.8) ·
**Owner** compiler (the result types, every `errors` append site) + format (the vocabulary) · **Motivating
case** S129 in CONSUMER_SUGGESTIONS_HISTORY.md (just-dna-registry's liaison seat, 2026-11-04) · *related*
RM377, RM131, RM218, RM359

**The gap.** RM131 gave the warnings channel a code per finding and `warnings_summary`; `errors` stayed
`list[str]` on `ValidationResult`, `CompilationResult` and `ClosureResult`. A consumer that grades a spec
must read an error's words to know which refusal it is. RM377 published the two phrases the reporter needs
today; this item is the general answer, the reporter's candidate (a).

**What it would be.** A code from a closed vocabulary on each error and an `errors_summary` beside
`warnings_summary`, by RM131's shape: derived in the same `mode="before"` validator, summing to
`len(errors)` or empty, never partial. A mode-laddered finding raised to an error under `strict` already
has a warning code, which is dropped on the error path today, so part of this is keeping a code that exists.

**Open questions, for the interview.**

1. **Pydantic's own errors.** A rejected row's message comes from pydantic and has no closed vocabulary.
   RM131 refuses both a partial summary and a catch-all key. So either every such error gets one code that
   names the finding (*a row the model rejected*), or the summary is defined over the coded errors only and
   says so. The first keeps RM131's rule; the second breaks it.
2. **The vocabulary's cost.** Codes are permanent within the major (P3, P5, P6), so the first set shipped is
   the one consumers key on. RM131 measured that the audit of emission sites is the cost; the container is
   near free (P9: a result-model field, nothing authored).
3. **The reporter's candidate (b)**, a field naming the strict-only module-level refusals, is narrower and
   cheaper. It is not taken here: it builds one consumer's split (module-level against per-row) into the
   model, a classification axis under P5, which the reporter named as the reason it might be wrong. With
   codes, each consumer draws its own line.

**Residuals** none yet.

## RM28 — Meta-conclusions (the predicate half)

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the move of the items parked on a corpus. **Unparks when** its own gate below is met: the corpus count, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Moved here from `ROADMAP_0_8.md` at the 0.8.0 cut (2026-11-05)**, unchanged but for the file it sits in: its combination half (the meta-table) shipped in 0.8 ([ROADMAP_HISTORY § RM28](ROADMAP_HISTORY.md#rm28--the-combination-half-the-meta-table)), and the decisions it was built to are in [history/ROADMAP_0_8.md](history/ROADMAP_0_8.md#rm28--meta-conclusions-the-combination-halfs-decisions-shipped-in-08). What waits is the predicate half's remainder (open-world negation, OR, *trans* phase), parked on the corpus below.

**Partly unparked, the pm (2026-12-22, D26):** "any two pathogenic variants in gene X" goes into 0.14 as `meta.csv`'s `min_count`, with the *trans* condition put as a question, and this item closing when it ships, in [PROPOSAL_0_14 § 7](proposals/PROPOSAL_0_14.md).

**RM302's residual (the lead, 2026-11-28).** RM302 gave variants, diplotypes, pharmacogenomic variants and bins optional lay and concise wordings of their conclusion in 0.10; registers for a `meta.csv` row wait for this item, since a meta-conclusion's predicate half decides what such a row concludes.

**Severity** medium (after the corpus) · **Status** open — **a minor, parked** · *before parking:* parked on a corpus — **and halved on 2026-08-13**:
the injected-cofactor half closed, the predicate half stays here · **Owner** format (schema + compiler)
· **Motivating case** combination annotations; disclosure policy

**For longevitymap v2 (2026-11-03):** KL-VS buffering in APOE4 carriers joins two loci on two chromosomes, so no haplotype holds it; added as a corpus entry there. See [the group](history/ROADMAP_0_8.md#longevitymap-v2--what-its-requirements-need-from-the-format-taken-into-08-as-a-priority-2026-11-03).

**Read this entry knowing how much of the original item has already dissolved.** Probing in 0.5 removed
most of it, and the 0.6 review removed the rest of the cofactor axis. What is left is genuinely small
and genuinely unsolved.

**The corpus this was parked waiting for has its first real entry (2026-09-02, [RM174](history/ROADMAP_HISTORY_0_6.md#rm174--a-claim-about-two-variants-in-trans-is-written-as-two-single-variant-rows-because-no-brick-holds-the-real-subject)).**
Not an argument — an adopted source whose grammar was counted. CIViC publishes molecular profiles as
boolean expressions over variants: of 1,964 profiles, **209 are multi-variant** — `AND` 141, `OR` 72,
`NOT` 1 — and they nest (`BRAF Amplification AND ( BRAF V600E OR BRAF V600K )`). Both halves of this
entry's surviving case appear there, with instances:

* **Economy, and it is this entry's own phrase.** Evidence item 8721 is a claim about
  `VHL S183L AND VHL D126N` whose description reads *"heterozygous compound mutation"* — two variants
  **in trans**, observed, cited. `HaplotypeRow` cannot hold it: a haplotype is same-strand co-location,
  so drafting it there asserts *cis* where the source says *trans*, silently, because no column carries
  phase for anything to contradict.
* **Open-world negation.** `MET Amplification AND NOT KRAS Mutation` quantifies over a set no module
  can close, on a class term rather than an enumerable allele.

The 72 disjunctions are the half that is **already expressible** — rows are a disjunction — which is
where this entry drew the line and it holds. **This is evidence for the corpus, not a reason to
unpark**: one source, one observed trans instance, one negation. RM174 carries the measurement; the
decision stays here.

**Second corpus entry, 2026-09-13 — and it is a routine clinical guideline rather than an oncology
molecular profile.** From [RM188](#rm188--the-competitor-survey--run-calwbios-and-genomis-pipelines-read-their-reports-and-re-fold-the-logic-into-module-mechanics)'s
ClawBio half ([`probes/CLAWBIO_SURVEY.md`](probes/CLAWBIO_SURVEY.md) § *pharmgx-reporter*). Their
pharmacogenomic report renders exactly one AVOID across 59 drugs, and it is **warfarin**, keyed
`"genes": ["CYP2C9", "VKORC1"]`. Our own `reference_examples/cyp2c9_warfarin_grch37/` carries the
CYP2C9 diplotype phenotypes in `diplotypes.csv` and the VKORC1 per-genotype claims in
`pharm_variants.csv`, **side by side, with nothing keying the pair** — which is this entry's surviving
"pairing across *subjects*" clause with a shipped module standing on it.

Three things make it sharper than the CIViC entry rather than a repeat of it:

* **It is the *drafter's* recorded gap, not an inference.** `pgx_draft`'s own comment says it:
  *"the guideline exists, it is a dosing algorithm over several genes rather than a per-phenotype
  recommendation, so nothing lands here and the author was told CPIC has nothing."* What shipped for it
  was a better **warning**, deliberately, not a table.
* **The competitor has no declarative form either.** ClawBio's answer is `"special": "warfarin"` — a
  hardcoded branch calling `get_warfarin_rec(profiles)`, for one drug out of 59. That is evidence the
  shape is genuinely hard, not evidence that everyone else solved it.
* **It is CPIC, so the population is countable.** The measurement this entry still wants, and the one
  cheap enough to do before any design: **how many CPIC guidelines are keyed on a gene *pair* rather
  than a single gene phenotype**, counted off the CPIC snapshot already provisioned. If the answer is
  three, this parks again with a sharper reason; if it is thirty, the economy argument changes.

**Third corpus entry, 2026-09-13 — and this one is a general-purpose grammar rather than a domain's
by-product.** From the same item's [round-2 roster](#rm188--the-competitor-survey--run-calwbios-and-genomis-pipelines-read-their-reports-and-re-fold-the-logic-into-module-mechanics):
SNPedia publishes **genosets**, boolean expressions over genotypes, and
[`zhaofengli/snappy`](https://github.com/zhaofengli/snappy) (`2d5255f`) has them extracted from a
MediaWiki dump into `data/genosets.json` beside 106,603 SNP entries. The grammar is
`and(rs4988235(C;C), rs182549(C;C))`, it nests, and a genoset may reference another genoset — the
haplogroup trees are built that way.

What makes it the sharpest of the three is that CIViC's profiles and ClawBio's warfarin branch each
fell out of one domain solving one problem, where **this grammar was written for consumer genetics in
general** and has been in use for over a decade. It is also the first entry where the *condition* side
and the *conclusion* side are both published, at scale, by one source.

**This entry and [RM16](#rm16--authored-prs-weights-a-scoring-file-not-a-manifest) are one axis at two
operators** — boolean here, weighted-sum there, with the enumerative combiner already shipped in
`diplotypes.csv` and covering the small-arity cases both would serve. RM16 carries the table setting
that out; read it before opening this one, and take the *where does the combining rule live* decision
once rather than twice. They stay separate items, because a categorical conclusion and a number
needing a reference distribution are different outputs.

**One argument from it does reach beyond the count, and it is [RM16](#rm16--authored-prs-weights-a-scoring-file-not-a-manifest)'s
rather than this entry's** (maintainer, 2026-09-13): genosets are a *familiar shape*, in use for over a
decade, and an author's ability to bring one across is an adoption signal in its own right. It bears
on this entry only as a reason the count below is worth running rather than as a reason to unpark —
this item is parked on a corpus, and a corpus is measured, not argued.

**It changes no decision yet, and the reason is the same one that has held twice.** The measurement
this entry wants from it is cheap and has not been done: **how many genosets are there, what is the
operator distribution, and how deep does the nesting go** — counted off `genosets.json`, which is a
committed file needing no network. A corpus of forty flat conjunctions argues differently from four
thousand nested ones. The licence is **not** the obstacle a first reading here made it: CC BY-NC-SA
3.0 US is established and adoptable as an unsellable share-alike module
([USE_CASES § 2e](USE_CASES.md#2e-republishing-a-licence-encumbered-third-party-corpus-as-modules-2026-09-13)).
What still has to be beaten is `reference_examples/apoe_epsilon`, which answers the two-variant case
with no predicate at all.


**Fourth corpus entry, 2026-09-13 — and it is the first where enumeration *succeeds* and the schema
around it complains anyway.** Raised by the maintainer from their own genotype: **Kulminski's
subdivision of APOE ε4 by linked TOMM40/APOC1 markers**, where a carrier is not simply *ε4* but
`1-0-0`, `1-1-0`, `1-0-1`, `1-1-1` — a binary vector over the ε4 call plus the linked sites, each
pattern carrying a different reported risk.

**This one is expressible today, and that is the finding rather than a reason to close.** Three
markers is eight patterns and at most thirty-six pairs, which is `haplotypes.csv` (one row per pattern
× defining marker) plus `diplotypes.csv` (pair → phenotype) — the shape
`reference_examples/apoe_epsilon` already ships for ε2/ε3/ε4 across rs429358 and rs7412, with one more
marker. The enumerative combiner is not beaten here, so **this entry argues for no predicate at all**.

**What it does show is the shape being outgrown at a different seam — the *subject*, not the
combiner** (the maintainer's reading, and it is the right one). Expressing it fires two shipped
warnings, and neither is a bug:

- **`composite_gene_cell`.** The haplotype spans TOMM40, APOE and APOC1; `DiplotypeRow.gene` is
  **required and single-valued** (`HaplotypeRow.gene` is optional, so only the diplotype half forces
  the choice). Labelling the locus `TOMM40-APOE-APOC1` publishes a gene name no registry index will
  match, beside its parts — which is exactly what the warning says. So the author picks between **one
  findable symbol and an honest locus label**, and there is no third option. `apoe_epsilon` never met
  this because ε alleles sit in one gene.
- **`diplotype_phase_ambiguous`**, conditionally. `HaplotypeRow` *is* same-strand co-location, so this
  translation is only honest if Kulminski's patterns are **phased haplotypes**. If they are unphased
  multi-locus genotype vectors, writing them as haplotypes asserts *cis* the source never claimed —
  RM174's trap exactly — and the pairs that collapse to one unphased genotype with different
  conclusions are what this warning already catches, telling a consumer with unphased calls to
  withhold.

**So the honest verdict is: yes, with caveats, and the caveats are the entry.** The format holds the
claim; what it cannot do is hold it *cleanly*. A use case that compiles only by choosing between
findability and honesty, and only under a phase assumption, has grown past the gene-keyed subject the
PGx tables were cut for — and that pressure lands on `DiplotypeRow`'s key rather than on any predicate
language. **Read against the other three entries, this is the one that argues RM28 may be the wrong
item for its own class of case**: CIViC's contribution was that enumeration *cannot* reach trans and
open-world negation, ClawBio's was that nobody has a declarative form for a multi-gene dosing
algorithm, SNPedia's was a general grammar at scale — and this one enumerates fine and still does not
fit. A locus-keyed subject would settle it and a predicate would not.

**The count this entry asked for, 2026-09-20 — and it is between the two numbers the question
named.** Measured off the provisioned CPIC snapshot (`cpic_snapshot_b0ffd4c6f010`, built 2026-09-02)
while answering S102, whose reporter had counted the same table from the other side: of **103 drugs**
with a recommendation row, **18 are keyed only on a gene pair** and none is keyed both ways — every
drug is single-gene or pair-keyed, never a mix — and `gene_count` never exceeds 2. By rows it is
**2,656 of 3,411** pair-keyed, which is what made the drafter's *"the snapshot has no row for it"*
false for a drug with 35 of them. The 18 drugs fall into **six pairs**:

| pair | drugs |
|---|---|
| CACNA1S + RYR1 | desflurane, enflurane, halothane, isoflurane, methoxyflurane, sevoflurane, succinylcholine |
| CYP2C19 + CYP2D6 | amitriptyline, clomipramine, doxepin, imipramine, trimipramine |
| NUDT15 + TPMT | azathioprine, mercaptopurine, thioguanine |
| ABCG2 + SLCO1B1 | rosuvastatin |
| CYP2B6 + CYP2C19 | sertraline |
| CYP2C9 + SLCO1B1 | fluvastatin |

Warfarin is **not** among them: it has no recommendation row at any arity, because its guideline is a
dosing algorithm rather than a recommendation table, so the ClawBio entry's case is the one CPIC drug
this count cannot reach. Read against the question — *three parks again, thirty changes the economy
argument* — eighteen drugs across six pairs is the middle: more than a warfarin-shaped exception,
less than a pattern the enumerative combiner is failing at scale, and every one of them is arity 2.
The drafter now names the partner gene instead of claiming absence (RM249), which is a message and
not a table; whether six pairs earn a pair-keyed subject stays the maintainer's decision, and this
entry stays parked on it. The reporter's reading — ClawBio keys each of these on a single gene and
never mentions the partner, *a lossy answer, not a model to copy* — is the right one and is recorded
beside the survey's plan item 1, which this measurement answers.

**Unmeasured, and flagged as such.** This is a *reported* case: the paper has not been read here, so
the marker count, the exact patterns, and above all **whether Kulminski phases them** are unverified.
That last one decides which of the two warnings above applies, and it is the first thing to establish
if anyone builds it. Separately, `just-module-creator`'s `assets/longevity_2026` was checked and does
**not** attempt this — it takes the opposite reading, collapsing the cluster to rs429358 as the shared
causal signal on colocalization evidence, with TOMM40/APOC1 named only in prose and no
`haplotypes.csv` at all.

Still **parked**, on the same rule: the corpus grows, the decision does not move until the count is in.

**2026-09-20 — the count is in, and it does not support the parking reason.** Measured directly off
the provisioned CPIC snapshot (`data/interim/cpic/`, `dataset: cpic_snapshot_3d2123598711`, built
2026-08-07, `recommendations.parquet` 3,411 rows), prompted by a peer session drafting ClawBio's PGx
corpus that hit it from the other side:

* **2,656 of 3,411 recommendation rows (78%) are `gene_count = 2`.** Multi-gene is not the exception
  in CPIC's recommendation table; single-gene is.
* **36 of 121 `(gene, drug)` pairs have no single-gene row at all.** For those the drafter writes
  nothing, because `CpicSnapshot.recommendations` filters `gene_count = 1` (deliberately — a row about
  CYP2C19 *and* CYP2D6 is not a statement about CYP2C19 alone) and the live client applies the same
  `len(phenotypes) != 1` filter.
* They are **recognisable clinical pairs, not edge cases**: TPMT+NUDT15 over the three thiopurines
  (azathioprine, mercaptopurine, thioguanine — 35 rows each); CYP2D6+CYP2C19 over five tricyclics
  (amitriptyline, clomipramine, doxepin, imipramine, trimipramine — 206 rows each); SLCO1B1 with
  CYP2C9 and ABCG2 over fluvastatin and rosuvastatin; CYP2B6+CYP2C19 over sertraline.
* **RYR1+CACNA1S is the one that breaks the fallback argument.** Seven drugs — the six volatile
  anaesthetics plus succinylcholine — and **neither gene appears in a single-gene recommendation
  anywhere in the table**. Elsewhere a module can at least carry the single-gene rule and lose the
  refinement; for malignant-hyperthermia susceptibility there is no single-gene rule to fall back on,
  so a module carries *nothing* for those seven drugs.

**Independently reproduced on a second snapshot, and the two units reconcile exactly.** The peer
session measured `cpic_snapshot_b0ffd4c6f010` and counted **drugs** where the above counts
**`(gene, drug)` pairs**: 103 drugs carry a recommendation, 85 single-gene, **18 pair-keyed across
six pairs** — NUDT15+TPMT (3 drugs), CYP2C19+CYP2D6 (5), CACNA1S+RYR1 (7), ABCG2+SLCO1B1
(rosuvastatin), CYP2B6+CYP2C19 (sertraline), CYP2C9+SLCO1B1 (fluvastatin). Those 18 drugs times two
genes each is **36 `(gene, drug)` pairs**, which is the number measured here from a different
snapshot built six weeks apart. Two denominators, stated apart deliberately
(`@two-surfaces-two-denominators`): *18 of 103 drugs* and *36 of 121 pairs* are the same fact at two
grains, and the drug grain is the more legible one to quote. **Warfarin is in neither**: CPIC's
warfarin guideline is a dosing algorithm and carries no recommendation row at all, so the shape this
entry was reopened on is not even the marginal case — it is off the end of the table.

**What this changes and what it does not.** It does not by itself unpark the entry: the economy and
open-world-negation objections in *What remains* are untouched, and a table keyed on two subjects is
still a design nobody has drawn. What it removes is the *premise* the parking rested on — that
pairing across subjects is a rare shape worth deferring until a corpus appears. Three sources now
carry it (CIViC 209 profiles, CPIC 36 pairs / 78% of rows, ClawBio's one hardcoded branch), and in
CPIC's case the pairs are the routine half of a guideline set this project already ingests and
drafts from.

**The smaller finding beside it is filed separately as S102** (peer report, 2026-09-20): the drafter
does not just skip these, it **misreports** them — the snapshot path's `knows_drug` returns `None`
unconditionally, so the `known is None` arm always fires and tells the author the snapshot *has no
row*, when it has 35 or 206 of them and filtered every one. That is `@answered-is-not-absent`
(answered-and-rejected is a fourth state; the row stays and the *reason* moves), and the arm's
remedy — consult the live API — reaches the identical filter. The fourth arm, the one whose text
names warfarin, is unreachable whenever a snapshot is present.

**A blood-group instance, S119 (2026-09-27): Lewis is keyed on two genes' *phenotypes*.** The
Lewis phenotype (Le(a−b+), Le(a+b−), Le(a−b−)) is a function of the FUT3 phenotype and the FUT2
secretor phenotype, not of either gene's diplotype. `just-dna-lite` shipped FUT2 secretor status as
its own module and left Lewis out for exactly this reason. It is the same subject-pairing shape as
CPIC's six gene pairs, outside pharmacogenomics, and like them it enumerates (a small table over two
per-gene phenotype vocabularies), so it argues for a two-subject key and not for a predicate.
Unbuilt, so it is corpus evidence and not a measured case.

**A longevity instance, 2026-11-03: KL-VS buffering in APOE ε4 carriers.** longevitymap v2's plan
(§4.2, protection type `BUFFERING`) holds that the KL-VS heterozygote matters in ε4 carriers. KL is on
chromosome 13 and APOE on 19, so no haplotype holds the pair, and both halves are already enumerable on
their own (KL-VS as two-SNP haplotype rows, APOE as `apoe_epsilon`). Like CPIC's gene pairs and Lewis, it
argues for a **two-subject key** over two enumerated per-gene states (3 × 6 rows), not for a predicate.
The plan's interim is `flags: conditional` plus prose, and that tag does nothing ([RM321](ROADMAP_HISTORY.md#rm321--variantrowflags-calls-its-reserved-tags-the-tags-the-tooling-acts-on-and-no-tier-acts-on-any-of-them)). Unbuilt; corpus evidence.

### What dissolved, so it is not re-proposed

- **No operator is missing.** Rows are a disjunction and columns are a conjunction, so the existing
  tables already span any finite boolean function over an enumerable set of genotypes: `OR` is two rows,
  `XOR` and bounded `NOT` are enumeration, and `haplotypes.csv` is same-strand `AND`.
- **APOE** — whose ε4 condition (`rs429358==C AND rs7412==C`) is the Constitution's own example of a
  predicate — was built with 0.4 bricks and **no predicate at all**
  (`reference_examples/apoe_epsilon/`). `HaplotypeRow` is a junction table, so same-strand co-location
  is what it already expresses.
- **The cis/trans motivation closed as a check, not a table.** `reference_examples/hfe_compound_het/`
  showed that a diplotype is already a statement about two homologs, so cis and trans are two rows —
  the relational notion the grammar was going to add is what a diplotype pair *is*. What building it
  surfaced instead was that the two rows are **indistinguishable without phase**, which shipped as
  `_cross_validate_phase_ambiguity` (a warning, never a block). A `requires_phase` column was rejected:
  it would make an author restate what the data determines and go stale the moment a haplotype is
  edited. **Confirmed from the caller side, S116 (2026-09-26):** a shipped `just-dna-lite` caller ran
  against this example and the enumeration held — because the module defines the *cis* allele
  (`C282Y-H63D`) as its own haplotype with its own diplotype row, the caller could *name* the
  ambiguity (`ambiguous`, both candidates) rather than guessing or reporting `no_match`. So this is a
  case where enumeration succeeds and no predicate is wanted, which is where the entry drew its line.
  The one thing the caller had to re-derive — *which* diplotype pairs are the phase-confusable set — is
  not a predicate the author states but a value the compiler already computes and discards, filed as
  [RM266](#rm266--the-phase-confusable-diplotype-pair-set-is-computed-at-compile-and-dropped-it-reaches-the-artifact-only-as-a-capped-warning-string), not here.

### What remains

- **Pairing across *subjects*** — no table keys on more than one.
- **Economy and intent** — "any two pathogenic variants in trans" over 300 of them is ~45,000 pairs:
  expressible, unwritable, unreadable.
- **Open-world negation** — "no pathogenic variant in this gene" quantifies over a set the module does
  not close, and absence is only assertable where the region was callable (`requires_callable`). No
  operator fixes this, and a negation feature ignoring it would **manufacture reassurance**, the worst
  failure mode this format has.

It also blocks the "shy module" signal.

### Why it stays parked

It waits on a corpus to generalize from — roughly 70% built; nutrigenomics and supplements do not exist
yet — because fixing a shape against four table kinds and then meeting the fifth is how a one-way door
gets spent badly (P3/P5).

The design thread, the starter shape and what is deliberately left open are in
[PROPOSAL_0_5.md § G3](proposals/PROPOSAL_0_5.md): a new **optional** table, a predicate that **never blocks**, a
grammar kept to the smallest thing covering the motivating case, and a **three-valued** algebra
(true/false/**unknown**, Kleene operators) — with `unknown` withheld, never reported and never negated.
Kleene matters concretely: a conclusion gated on "ε4 present AND QUAL ≥ 60" is decidably **false** at
ref/ref whatever the quality was, so a blanket withhold-on-any-unknown would be strictly worse than the
tables it replaces.

### The cofactor half — CLOSED in the 0.6 review, do not re-open as a general mechanism

The original item proposed **injected cofactors**: values the consumer supplies at query time that a
module must never hold, in three classes. Two of the three were resolved in 0.5 by making them **plain
columns** — clinical context became `DiplotypeRow.clinical_context`, call quality became
`quality_from` / `min_quality` (RM29) — and neither needed a general mechanism.

**Decided 2026-08-13: the general "injected cofactor" mechanism is dropped as never-earned.** Each
remaining class gets the same treatment — a plain column, on demand, one at a time. Two classes wait:

- **Ancestry** — a panel-scale inference, not derivable from a curated module's own gnomAD frequencies,
  since real models do not rely on single SNPs.
- **Family structure** — **this is RM10**, folded in here on 2026-08-13. A declarative trio / de-novo /
  Mendelian-consistency expectation is only meaningful once the consumer supplies family structure at
  query time, which makes it a cofactor class rather than its own item. Designing it separately would
  fix a shape for one class before the axis exists. It was on-demand-only and shapeless for its whole
  life; it stays that way, here.

Neither is built until a real module needs it.

**Read beside RM542 (2026-12-14, S198).** A multi-SNP model combining per-allele weights through a link is
filed as [RM542](ROADMAP_HISTORY.md#rm542--a-module-cannot-carry-a-multi-snp-prediction-model-intercepts-per-allele-weights-a-link-so-irisplex-has-no-home):
a weighted combiner with a categorical output, beside this entry's boolean one. Nothing here changes. Whoever opens
either reads both, as this entry already asks of RM16.

## RM405 — an offline enrichment's floor is the Ensembl snapshot's lookups, and the snapshot has no rsID index

**Parked, the pm (2026-11-07)**, as filed from S133. An offline enrichment takes about 10 s a module, which nobody reported as a problem: S133's complaint was the online path. The cheap half (measure the four queries, fewer scans) buys seconds; the real fix is an rsID-sorted layout, which is the snapshot builder's. **Unparks when** a consumer reports offline enrichment time as a problem (a sweep or a deadline it misses), the snapshot builder offers an rsID-sorted layout under RM303's contract, a scope the maintainer highlights touches it, or the roadmap is empty.

**Severity** low · **Status** open — **a minor or a patch, parked** (class by design) · **Owner** enricher
(`resolver._lookup_rsid_candidates`, `_lookup_positions_by_rsid`, `_lookup_rsid_sets_by_position`,
`_lookup_rsids_by_position`) · **Motivating case** S133 in CONSUMER_SUGGESTIONS_HISTORY.md · *related* RM372,
RM303

**The gap.** The registry measured 9 of an offline enrichment's 10 s in four duckdb queries over the snapshot's
parquet view. Two of the four are rsID lookups and two are by position (the registry's note calls all four
by rsID); each scans the 1.17-billion-record snapshot with no index. Which query costs what was not measured
here.

**What it would be.** Measure the four first. Then either fewer scans in one run (one rsID pass, one positional
pass), or a lookup the snapshot's sort order serves. **Residuals, to be stated at closure:** an rsID-sorted
sidecar or an index is the snapshot builder's, prepare-annotations, and its layout is RM303's contract.

## RM406 — dbSNP witnesses only the indels REST was asked about, though the run already holds its placement for every rsID

**Parked, the pm (2026-11-07)**, split from RM398 on the maintainer's ask: "I was suggesting potentially adding one. As a separate item, for future." RM398, the next patch, puts dbSNP where REST was and no further. **Unparks when** RM398's build has counted dbSNP-versus-snapshot disagreements over the registry's replay and the count says what a disagreement should do, a consumer reports a misplacement outside REST's subjects, a scope the maintainer highlights touches it, or the roadmap is empty.

**Severity** low · **Status** open — **a minor or a patch, parked** (class by design: report-only adds counts,
withholding changes which loci are written) · **Owner** enricher (`placement.py`, `identifiers.classify_rsid`) ·
**Motivating case** the maintainer's ask, 2026-11-07; S117 and S132 for the class of error · *related* RM398,
RM267, RM292, RM303

**The cost is not requests.** The maintainer's worry: "On any placed = very high cost, imagine 1M rest calls.
Should be some flag. Some bayesian sampling maybe?" dbSNP's placement comes from the merge check's
`esummary db=snp`. Every online run already sends that for every rsID it carries, on by default
(`verify_rsids=True`), 200 ids a request (`EutilsSettings.batch_size`). So widening asks nothing new and asks
REST nothing: a million-rsID module costs 5,000 esummary requests today, whether their SPDI is read or not.
What widening costs is:

- **which loci a run withholds:** every substitution or ClinVar-held indel dbSNP disagrees with would be
  withheld, and `strict` refuses a subject with every locus withheld;
- **comparison work:** an indel's left-alignment reads the reference; a substitution's comparison reads none.

**What it would be, cheapest first.**

1. **Report only.** Compare every placed rsID with dbSNP and count the disagreements in `placement_agreement`'s
   detail, withholding nothing beyond RM398's subjects. It needs no flag, since it costs no request and changes
   no written row; it says how often the snapshot and dbSNP part.
2. **Withhold**, if what (1) counts shows dbSNP is right where they part. A flag only if two deployments want
   different answers (`@retry-attempt-floor`).

**Sampling answers a different question:** whether a snapshot as a whole is sound, asked once per snapshot
rather than per module. A sample of the snapshot's indels checked against dbSNP at build or provision time
would estimate its misplacement rate with an interval. What a sample can and cannot say, worked on 2026-11-07:

- **A systematic error is settled by a few samples.** The maintainer: "bayessian samples answers alignmend with
  absurd confidence on 5000 samples." If the whole snapshot, or one event kind in it, is off by one, nearly
  every sample disagrees. Even allowing 1% chance disagreement per sample, 10 disagreeing samples in a row is
  about 10⁻²⁰ (near 9 sigma), and 5,000 is beyond any table.
- **A class error is measured, if the sample is drawn from that class.** The known misplacements are
  insertions (S117; S132's 38% of insertions on two chromosomes), so the sample is drawn from indels, not from
  all records, where substitutions would swamp it. 5,000 indels put a 38% rate at ±1.4%.
- **A rare per-record error is not found.** With no disagreement in 5,000, the 95% bound on the rate is about
  3/5,000, 0.06%; at the snapshot's 1.17 billion records that still allows hundreds of thousands. S117's single
  ABO insertion is of that kind. That is why the per-module comparison stays: it costs no request and checks the
  very records a module uses.

**Residuals, to be stated at closure:** that
snapshot-wide audit is the snapshot builder's (prepare-annotations, under RM303's contract), or a provision-time
check filed on its own.

## RM419 — a client that builds its own pacing gate paces per instance, not per service, beyond NCBI too

**Filed by the lead (2026-11-08)** while building RM418, which fixed this for NCBI E-utilities alone, as the pm
sized it. The same error class has a second instance: Ensembl REST limits requests per address (15/s), and two of
our clients ask it with a gate each, the resolver (`ensembl.EnsemblResolver`, `EnsemblSettings.interval` 0.1 s)
and the LD pass (`ld_pairs`, `LD_MIN_INTERVAL` 0.1 s). A run that resolves and fetches LD pairs at once, or a host
running two enrichments in one process, paces each to the full rate.

**Severity** low · **Status** open — **a patch, decided: the Ensembl pair, the next patch on `main`** (unparked by the pm 2026-12-23, below) · **Owner** enricher (`net._service_gate` and every
client that builds a `PacingGate` by default) · **Motivating case** RM418's build · *related* RM418, RM396, RM404

**The gap, by client.** Each builds its own gate when not handed one: `ensembl`, `grch37`
(`grch37.rest.ensembl.org`, a second host with its own limit), `ld_pairs`, `gnomad`, `civic_api`, `clingen_allele`,
`atlas_client`, `gwas`, `clinvar_gkm`, `currency`, and the private-gate clients RM396 names (`pgs`, `litvar`,
`pharmvar`). Whether each is a per-address budget, and so the same defect, is a question per service; `litvar`
is on `ncbi.nlm.nih.gov` but is not E-utilities, so whether it shares NCBI's address budget is unmeasured.

**What it would be.** RM418's mechanism, taken by each client whose service limits per address or per key:
`net._service_gate(<service>, interval)` instead of `PacingGate(interval)`, keyed by service so two unrelated
budgets at one interval stay apart, and the two Ensembl clients on one key. The enricher conftest already resets the
registry per test. No public name moves, so it fits a patch; whether it is one, and which clients, is the pm's.

**Sized, the pm (2026-11-08): parked, not built in 0.8.x now.**

- **No run of ours meets it.** The enricher runs its passes one after another; the only thread pools are in two bulk
  builders (`alphagenome_avi_build`, `opentargets_build`), and neither reaches Ensembl REST. So the resolver and the
  LD pass never ask Ensembl at the same moment, and no other pair on the list does either. The defect needs a host
  that runs two enrichments as threads in one process, which is the question put to the registry for RM418 and still
  unanswered.
- **No incident.** Nobody has reported a 429 from Ensembl, or from any service on the list, in a run where two of
  our clients shared a process. RM418 had the registry's ask behind it; this has the mechanism only.
- **The fix's own risk is the keying, not the code.** Each change is one line, but each key is a claim that two
  clients spend one budget. A wrong key slows a run (two budgets paced as one); a missing one is today's state.
  Half the list is unmeasured on exactly that point: `litvar`, `PmcIdConverterClient` and `PmcBiocClient` sit on NCBI
  hosts but are not E-utilities, and `grch37` is its own host.
- **Unparks when** either (a) a run reports a rate-limit refusal from a service on the list while two of our
  clients shared a process, or (b) the registry says it runs enrichments as threads in one process. Either can
  happen while this is parked, so the gate is honest (the gate audit has its row).
- **When it unparks, start with the Ensembl pair** (resolver and `ld_pairs` on one key, `grch37` on its own): the
  one pair whose shared per-address budget is documented. Each further client joins only with its service's limit
  measured or quoted from its documentation, and a key per service, never one per interval.

**Unparked, the pm (2026-12-23): condition (b) holds.** The registry's correspondence seat says that since its 0.28.2 it
runs enrichments as threads in one process, and that its resolver and LD client can ask `rest.ensembl.org` at the same
moment, each at 10 requests a second. It read this from its code; nobody has seen a 429. Two clients at 10 pass the
documented 15 per address, so the Ensembl pair is built: the resolver and `ld_pairs` on one key, `grch37` on its own. The
other clients stay out until each one's limit is measured or quoted.

## RM424 — a verification record carries no binding of its own, so a reader cannot tell which checks are current

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-11-09, at RM423's sizing; filed at its
closure) · **Owner** format (`VerificationRecord`, `merge_records`) + enricher (`record_verification`) + compiler
(the verification block's staleness read) · **Motivating case** S139's candidate 2 · *related* RM423, RM45, RM72,
RM284

**The gap.** `verification.json` is bound once, at the document (`VerificationDoc.module_hash`). RM423 made a run
over moved authored bytes keep only its own records, so the document never signs an earlier record under a binding
it was not computed over; the price is the history. An earlier answer about other bytes is now dropped rather than
kept and marked, so a reader cannot see that a check was put once, over which bytes, and is not current. Per-record
`checked_at` survives on the records that stay, and nothing compares it.

**What it would be.** S139's candidate 2: a `module_hash` on each `VerificationRecord`, the binding that record was
computed over. `merge_records` could then carry every record across an edit, and the compiler reads each one as
stale on its own, as it reads the document today. A new optional field, so a minor; whether it joins
`VERIFICATION_FACT_FIELDS` (and so moves published signatures) is the first design question, answered against
RM129's reasoning for `producer` and `checked_at`.

**Parked, the pm (2026-11-09).** A new field is a minor, and a minor takes the zones the maintainer names, nothing
by default. **Unparks when** a reader asks to see which checks are current without re-running them, or wants the
history RM423 now drops. Either can happen while it is parked: S139's reporter already proposes, on their side,
reading a record whose `checked_at` predates their newest authoring edit as not current, which is the first.

**Residuals** none yet.

## RM429 — `GwasResult` carries no count of the page-size refusals RM428 counts, so a caller over MCP never sees the Catalog's ceiling move

**Severity** low · **Status** open — **a minor, parked** · **Owner**
enricher (`gwas.py`) · **Motivating case** S144 (CONSUMER_SUGGESTIONS_HISTORY.md) · *related* RM428, RM354, RM100

**The gap.** RM428 counts each first request the Catalog refused for its `size` on the client
(`GwasCatalogClient.size_refusals`). It adds them to `requests_made` and logs one warning per run when any occurred.
`GwasResult` carries no count of its own. A caller that runs the pass in process and hands the result on, as the
reporter's plugin does to an agent over MCP, never reads the server's log. On that path the only trace is
`requests_made` rising by one per refused rsID, which reads as ordinary cost. The pass still succeeds at the
Catalog's default page, so nothing else prompts a look. This is the shape `@dont-discard-computed` names: the pass
computes the number and then leaves it out of the place where it reports every other cost (`p_value_underflows`,
`unparsed_effects`, `unusable`). Today the Catalog accepts 500. The reporter's lead measured 0.8.4 live (rs1421085,
223 associations, no refusal), so this concerns the next drop, not a failure now.

**The ask.** `size_refusals: int = 0` on `GwasResult`, set from the count the pass already keeps as
`size_refusals`. The CLI's summary line prints it beside the other counts. It is a new field on a public type, so it
is a minor under RELEASE_CYCLE's rule for `main`. With no minor branch open, it is filed and waits.

**Two facts for the sizing.** First, 0.8.4 as published already gives a caller the number. `enrich_gwas` takes
`client=`, and `GwasCatalogClient.size_refusals` is a public field. A caller that injects its own client and reads
the field after the run has the count today, with no log parsing. Second, that field is itself a new public name,
and it landed on `main` in RM428's patch. Under the same rule it would have taken a leading underscore, as RM401's
and RM403's names did in `b6ea746a`. It is published now, so taking it back would be a removal. RM429's field is
the place where a result reader looks, and the client's field stays as it is.

**Sizing (pm, 2026-11-11): parked.** No refusal has happened since RM428 (the reporter's live run saw none), a caller
can read the count today through the client it injects, and the field is a minor with no zone to go in. **Unparks**
on a run that reports a counted refusal, or a consumer that cannot inject its own client. Then it is a near-free
field and rides whichever minor is open.

**Residuals** none yet.

## RM345 — `SourceRow` cannot state five licence shapes: AlphaGenome's four, and a host licence that defers to owners a row cannot name

**Parked, the pm (2026-11-16)**, out of `ROADMAP_0_9.md`, under the maintainer's rule for smaller minors (2026-11-15: "lets make em smaller"), [desk #326](https://github.com/winternewt/desk/issues/326) item 3, applied on its default. **Unparks when** a module drafts rows from a source whose licence takes one of the five shapes and the compile gate or the registry's publish gate decides it wrong, or the registry asks for one of the shapes as data, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** medium · **Status** open — **a minor, parked** (new optional `sources.csv` columns or a sibling table;
authored layer, full cost under P9), design first, placed in 0.9 by the pm, parked 2026-11-16 · **Owner** format + enricher ·
**Motivating case** RM333's Open Targets L2G read (`ROADMAP_0_8.md`) and `probes/ALPHAGENOME_ATLAS.md` §2.6 ·
*related* RM333, RM27, RM191, `@a-hosts-terms-are-not-its-contents-terms`, `@licensing-as-data`

**The gap.** `SourceRow` carries `share_alike`, `commercial_use`, `redistribution` (recorded, gated nowhere) and
`declared_use`. Five real licence shapes have no field:

1. **Holder eligibility** (AlphaGenome §2.1): "a commercial entity may not hold this at all" is not
   `commercial_use=False`, which only says the data may not be sold.
2. **A field-of-use bar** (AlphaGenome §2.4/4): no training of models on it, which binds a non-commercial lab too.
3. **Revocability with a delete obligation** (AlphaGenome §2.3): every source so far, at worst, stops being
   fetched. This one can compel deletion of derivatives already distributed, against P4's frozen digests.
4. **Notice of modification must travel** (AlphaGenome §2.4/5): `notice` carries the terms notice, but a
   threshold slice is itself a modification the terms ask to be declared.
5. **A host licence that defers to the original owners** (Open Targets, from RM333): data marked CC0, with "no
   restrictions other than those provided by the original data owners". `@a-hosts-terms-are-not-its-contents-terms`
   writes the host's terms as the floor and lets each record override them. An L2G row cannot name its owner,
   though: it reaches its study only through `studyLocusId`. So the override has nothing to key on, and the
   floor states less than the terms impose.

**Not decided here.** Whether each shape is a column, a vocabulary member on an existing axis, or a sibling
table. Which of them a compile gate reads, given that `redistribution` is still ungated (RM27). And how shape 5
says "deferred to owners not named per row" without claiming a value: a three-valued reading, where unknown is
withheld rather than written as permissive. AlphaGenome §2.6's (e) and (f) are existing gotchas, not gaps, and
are not reopened here.

**Residuals** none yet.

## RM286 — PharmVar's research-use-only, personal-key restriction lives in `notice` prose, and RM27 closed without the axis RM38 handed it

**Parked, the pm (2026-11-16)**, out of `ROADMAP_0_9.md`, under the maintainer's rule for smaller minors (2026-11-15: "lets make em smaller"), [desk #326](https://github.com/winternewt/desk/issues/326) item 3, applied on its default. **Unparks when** the same as RM345's, whose design it shares, or a PharmVar-drafted module reaches the registry's publish gate, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Stays in 0.9, the pm (2026-11-05)**: it is the same design question as RM345 (a licence shape `SourceRow` cannot state), which stays for longevitymap v2's Open Targets rows. The status line below predates this.

**Severity** low · **Status** open — **a minor, parked** · **Owner** format (`SourceRow`) +
enricher (the PharmVar terms constant) · **Motivating case** RM38's *"belongs to the RM27 design
round"*, a pointer to an item that closed without it, found by the 2026-09-27 postmortem sweep (P13)
· *related* RM38, RM27, `@pgx-research-only`, `@gated-source-caches`

RM38 declined a `SourceRow` column for PharmVar's restriction (research use only, a non-transferable
personal key). The restriction is narrower than `commercial_use=False`, so today it lives only in
`notice` as prose. RM38 handed the axis to *"the RM27 design round, which already owns 'the recorded
axes do not cover every real restriction'"*. RM27 shipped in 0.6 as a record-only redistribution
verdict with the registry named as enforcer. It designed no further axis, so the handoff landed
nowhere.

**One premise to correct before designing.** RM38 sized the column as 1.0 because *"a new column on an
existing parquet moves every compiled module's digest"*. A digest moving is not by itself a reason to
defer (the house coding standards say so), and a new optional column is minor-legal under P3 and P8.
So this is a minor if built.

**What to decide.** Whether research-use-only and personal-key are one axis or two, and whether
either is tri-state like `share_alike`/`commercial_use` (an unestablished permission is never a
permission). Also whether the compile gate reads it, or it stays recorded-only like `redistribution`.
A new authored-schema column costs the full P9 price, though `sources.csv` is mostly machine-written.

## RM358 — a DOI-only literature answer is never pinned, and bioRxiv's own full-text route is unused

**Parked, the pm (2026-11-16)**, out of `ROADMAP_0_9.md`, under the maintainer's rule for smaller minors (2026-11-15: "lets make em smaller"), [desk #326](https://github.com/winternewt/desk/issues/326) item 3, applied on its default. **Unparks when** a module that reaches compile carries a DOI-only (`pmid=NONE`) citation a downstream check needs pinned, or an author asks for a bioRxiv full text the tools cannot reach, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**0.9, filed 2026-11-04 by the lead**: RM349's two residuals, found by its builder.

**Severity** low · **Status** open — **a minor, parked** · **Owner** enricher (`literature`) + compiler (the
`literature.csv` checks) · **Motivating case** the RM349 builder's report, 2026-11-04 · *related* RM349, RM336

**One class: a `pmid=NONE` citation is checked, but the answer goes nowhere a downstream check reads.** Two
instances:

1. RM349 checks a DOI-only row's existence and quote, but the answers are not pinned in `literature.csv`, which
   keys on PubMed ids. The compiler's quote counter, its licence check and its title-as-quote check read
   `literature.csv`, so none of them ever sees a `pmid=NONE` row.
2. The quote is matched only where Europe PMC holds the preprint's text. bioRxiv's own API publishes a `jatsxml`
   link for every bioRxiv and medRxiv preprint, a wider route than Europe PMC's subset, and no client reads it.

**The fix, as one rule.** A DOI-only answer is pinned in `literature.csv` under its DOI, so every check that reads
the table reads it too; bioRxiv's `jatsxml` becomes a full-text source for the quote check, as a new source with
its own `SourceRow` and licence probe, not a branch inside an existing client.

**Residuals** none yet.

## RM360 — four longevitymap v2 rows the 0.8 shape cannot hold, found by writing 0.8's reference examples

**Parked, the pm (2026-11-16)**, out of `ROADMAP_0_9.md`, under the maintainer's rule for smaller minors (2026-11-15: "lets make em smaller"), [desk #326](https://github.com/winternewt/desk/issues/326) item 3, applied on its default. **Unparks when** the next version of longevitymap v2, or another module, needs one of the four rows written, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**0.9, filed 2026-11-04 by the pm**, from the lead's report on the 0.8 reference examples. None is built in 0.8.

**Severity** low · **Status** open — **a minor, parked**, each gap weighed when it unparks · **Owner** format
(columns) · **Motivating case** the 0.8 reference examples, 2026-11-04 · *for* longevitymap v2 · *related* RM323,
RM328, RM334, RM335

**One class: a v2 fact has a value and no cell to put it in.** Four instances:

1. **An allele's odds ratio has no numeric home on `meta.csv`.** A composite row states a direction and a
   conclusion. It cannot state the number its citation gives for the allele.
2. **A tag SNP standing for an HLA allele has no column.** `proxy_rsid` points from one variant to another. It
   cannot point from a variant to an `allele_function.csv` allele such as an HLA type.
3. **A GenAge entry cannot be cited in `model_organisms.csv`.** The row has `pmid`/`doi` and no slot for a
   database entry id.
4. **An r² cannot say which lead allele the proxy allele travels with.** The computed LD pair carries r² and the
   population, but not the allele phase, so the effect allele cannot be carried across the proxy.

**How to weigh them (the standing rule).** Fewest entities first. Before any new column, check whether an
existing column or a meta-table row already holds the fact: for (1), a citing table's effect columns joined
by the member; for (4), a computed field, since the phase comes from the same LD lookup that fills r². A gap
whose only case is one example row waits for a second case.

**Residuals** none yet.

## RM450 — a snapshot pull takes no lock on the cache directory, so two pulls into one cache share their `.part` names and the pull record

**Severity** low · **Status** open — **a patch, parked** · **Owner** enricher (`download._provision_snapshot`, `ensure_snapshot`, `cache pull`) ·
**Motivating case** the pm's check request from RM437 on `0.9` (2026-11-17): the groups' pull record is rewritten without a lock, "as the core's is" · *related* RM437, RM445, RM231

**Checked on `main` (`5ff00802`).** `download.py` takes no lock of any kind. The one `flock` in the enricher is
`transaction.spec_lock`, over a spec directory. A pull stages each file at a fixed name (`<file>.part`,
`release.json.part`, `manifest.json.part`), renames it, and rewrites the pull record with `atomic_write_text`. Two
pulls into one cache, such as an `enrich` provisioning while a `cache pull` runs, or two module runs sharing a cache,
write to the same `.part` paths. One may rename or remove the other's partial file, and the last record written
wins. The record is never torn (atomic), but it may describe the other pull's file set.

**No incident.** Nothing here was reproduced, and no run is known to have failed this way (`@argue-from-incidents`).
That is why the severity is low and the status asks the pm whether to keep it. If kept, the shape is
`@flock-not-a-lockfile`: an advisory `flock` on the cache directory's own descriptor for the whole pull, as
`spec_lock` does for a spec, with the same warning where `flock` cannot hold. RM437's groups on `0.9` inherit it.

**Class.** A patch: no schema, column or vocabulary moves (P3), nothing authored (P9).

**Parked, the pm (2026-11-18)** (`@argue-from-incidents-not-mechanisms`): nothing reproduced it and no run is known
to have failed this way. **Unparks when** a pull is seen to leave a wrong file or record, or a host reports running
two pulls into one cache at once (the registry's proxy hosts are the likely first). The fix is then the shape above,
about 30 minutes, and RM437's groups on `0.9` inherit it.

**Residuals** none yet.

## RM457 — no public read answers a lead parquet's row grain, so a consumer maps parquet to CSV and adds the locus columns by hand

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-11-26; unparks below) · **Owner** compiler (`hints`) ·
**Motivating case** S159 in CONSUMER_SUGGESTIONS_HISTORY.md (just-dna-lite, 2026-11-19) · *related* RM43, RM449

**What was seen.** just-dna-lite sorted a streaming join on a row key it wrote from memory, missed three of
`pharm_variants`' five key columns, and emitted a different drug order every run. The key was readable all
along: `hints.key_fields("pharm_variants.csv")` returns exactly the five (S48, S51). What no public name answers
is the question a consumer of the **artifact** asks:

- `key_fields` is keyed by the CSV an author writes, and a consumer holds parquets. The map is one stem
  everywhere but `weights.parquet` ← `variants.csv`, which a consumer has to know.
- The key is the **authored** row's identity, not the parquet's grain. An rsID row resolution expands onto
  several loci becomes one parquet row per locus (RM43, RM449), sharing the key and differing in `chrom`,
  `start`, `ref` and `alts`, so a sort over the key alone still ties.

The documentation half shipped with the reply (CONSUMING.md § "What one row is"). This item is the code half.

**Candidate.** A read keyed by the lead parquet's name (`LEAD_PARQUETS`), returning the declared key, the
`rule`, and the columns that make the parquet's rows distinct where expansion ran, derived from the same
`_KEY_FIELDS` so it cannot drift. A new public function is additive, so a minor. **Against it**, for the pm to
weigh: with the doc, a consumer restates only the stem map and the locus columns, both stable, and the reporter
named the alternative of sorting on every column, priced by them as too slow on list columns.

**Parked, the pm (2026-11-26).** The documentation half answers the reporter's case, and the reporter's own
alternative was priced by them. **Unparks when** a second consumer maps a parquet's row grain by hand, or a consumer
asks for the read; either can happen while this is parked, so the gate is honest (the gate audit has its row).

**Residuals** none yet.

## RM412 — a rebuild cannot ask a source for its newest release without downloading the payload (half 1's per-lane probe, parked)

**Severity** low · **Status** open — **a minor, parked** · **Owner** enricher (a `CacheLane` field per lane) ·
**Motivating case** the maintainer, 2026-11-07 ("only download headers/metadata"), RM411's residual · *related*
RM411, RM413, RM416

**What is left of RM412.** Its half 2 (the 0.8 line's private names made public, `opentargets publish` and
`clinvar-gkm publish`) and half 1's `--rehearse-download` flag shipped in 0.9.0; that record is
[ROADMAP_HISTORY.md § RM412](ROADMAP_HISTORY.md#rm412--a-dry-run-cannot-rehearse-the-download-and-the-08-lines-private-names-wait-for-their-public-ones).
Half 1's cheaper part is open: per lane, the source's newest release and the bytes a build would fetch, asked of
the source without the payload. That needs a probe per lane (a `CacheLane` field), which
`docs/UPSTREAM_DATA_SOURCES.md` measures by hand today, and RM413's gates still read that release off the liaison's
hand-kept table.

**Parked, the pm (2026-11-16)**, out of 0.9's scope ([desk #326](https://github.com/winternewt/desk/issues/326)).
**Unparks when** an operator reports a rebuild that downloaded a source only to learn nothing had changed, or a scope
the maintainer highlights touches it, or the roadmap is empty.

**Residuals** none yet.

## RM483 — no provisioning lane places the reference GRCh38 FASTA, so every host fetches, unpacks and indexes it by hand

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-11-28) · **Owner** enricher (`prepare_caches`,
a lane that places the FASTA and its `.fai`) · **Motivating case** S166 item 1 and S167 option 2 (the registry,
2026-11-27/28), recorded under RM385 in [history/ROADMAP_0_10.md](history/ROADMAP_0_10.md) · *related* RM385

**What 0.10 ships.** RM385 reads an operator's own indexed GRCh38 FASTA (`--sequence-uri fasta+file:///…`), checks
each contig against its refget digest and caches the digests beside it; S167 added `just-dna-enricher fasta index`.
The FASTA itself stays host-provisioned, the pm's decision for 0.10: NCBI's `GCF_000001405.40` binds all 25 primaries,
the first digest pass takes about 393 s, and a published lane would mirror about 3 GB the source already serves. So
each host downloads, unpacks and indexes it by hand.

**What it would be.** `prepare_caches` (or a lane of its own) fetches the NCBI file, unpacks it, writes the `.fai` and
does the first full digest pass into `.refget.json`: S167's option (2), which RM385 left as a won't fix for the
registry to ask for again.

**Parked, the pm (2026-11-28).** **Unparks when** a host asks for it, or a second host provisions a FASTA by hand; either
can happen while this is parked, so the gate is honest (the gate audit has its row).

**Residuals** none yet.

## RM484 — `draft-panel` prints the merged `panel_provenance:` block for the author to paste; nothing edits `module_spec.yaml` in place

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-11-28) · **Owner** enricher (`clinvar_draft`,
`draft-panel`) + format (a YAML round trip that keeps the author's comments) · **Motivating case** RM265's shape
paragraph (the pm, 2026-11-28) · *related* RM265

**What 0.10 ships.** RM265 moved `genes`, `significance` and `reference_sha256` into `panel_provenance:` and has
ClinVar `draft-panel` print the merged block (dry run included), which the author pastes into `module_spec.yaml`.
Writing it in place was left out: the drafters append rows to CSVs and never rewrite the spec, and a YAML rewrite
must keep the author's comments and key order.

**What it would be.** `draft-panel --write-spec` (or the default) merges the block into `module_spec.yaml` itself,
keeping comments and order, and refuses where the authored block and the snapshot disagree, as the printed block
already does.

**Parked, the pm (2026-11-28).** **Unparks when** an author asks to edit the block in place rather than paste
`draft-panel`'s output, or reports a lost paste; either can happen while this is parked, so the gate is honest (the
gate audit has its row).

**Residuals** none yet.

## RM497 — a module with two weight scales can say so only in `weighting.note`, so a consumer sums them

**Severity** low · **Status** open — **a minor, parked until a second module mixes two weight scales** (the pm, 2026-12-06; was 0.12's interview) ·
**Owner** format (`VariantRow.weight`, `Weighting`) · **Motivating case** S176 in
CONSUMER_SUGGESTIONS.md ([dna-seq/just-dna-compiler#54](https://github.com/dna-seq/just-dna-compiler/issues/54),
just-dna-curation, 2026-11-29) · *related* RM92, S36, RM90

**What was seen.** A downstream coronary module authors `weight` on two scales: −ln(OR) per effect-allele copy on its
anchor GWAS leads, an expert's hand-set scale on its legacy rows. Its `weighting.note` says not to sum them; the
just-dna-lite report sums every row's weight into one header number. Nothing a reader can parse says which row is on
which scale.

**What the format decided before** (RM92, shipped 0.6.0, `history/ROADMAP_HISTORY_0_6.md`): `Weighting` is
module-wide free text (`scale`, `method`, `note`) **by design**: "a weighting methodology is module-wide, and
repeating it on every row is exactly the authoring burden the human-authorable gate exists to price." A per-row
*precedence* rule was refused because it "puts two methodologies in one summable column"; "a consumer picks a table
wholesale rather than blending row by row." This module is the case that premise did not foresee: two methodologies
in one module, by the author's choice, already stated in prose.

**The fork (the maintainer's):**

- **Keep RM92's premise:** one module, one scale. The answer is to split the module by scale, today, with nothing
  built. Its cost: S36 refused a split when the criterion was source coverage, because membership churns with every
  new paper. Here the criterion is a curation tier, which may churn less, but a legacy row promoted to an anchor still
  moves between modules.
- **Widen it:** label the scale where it varies. Either the reporter's option 1 (an optional `weight_scale` id on
  `variants.csv`, with `weighting.scales` naming each id's formula, cap and whether it sums with others), or option 2
  (`weighting.scales` with row selectors, no new column). Both are minor-legal (new optional column or field). Option
  1 is explicit per row and survives reordering; option 2 spares the table but makes a selector grammar, a second way
  to name rows. A label differs from the refused precedence rule: it says which scale a number is on rather than
  choosing between two numbers.

**Nothing to build before the fork.** A consumer fix (render per scale) needs the field first, as the reporter says.

**Sized (the pm, 2026-12-04): a minor, 0.12, its fork in 0.12's interview.** It reopens a decision the maintainer
made (RM92) and each arm has a real cost, so it is an even minor's item under tic/tac. If the answer is "widen",
the pm's recommendation for the interview is option 1, a per-row `weight_scale` id: it names rows the way the table
already does, where option 2 adds a selector grammar. The reporter can split the module today with nothing built.

**The motivating case withdrew (S177, 2026-12-04, a comment on #54).** just-dna-curation's maintainer decided its modules carry no per-variant weights (direction and evidence tier per row; an overall number only from a published polygenic score), and the coronary module now writes every `weight` empty (just-dna-curation@4603716). The reporter no longer needs this to ship, and says the gap stands for any module that sums weights. So no module known to us mixes two scales today: severity drops to low, and whether 0.12 still asks the fork, or the item parks until a second module mixes scales, is the pm's to place.

**Placed (the pm, 2026-12-06): parked, out of 0.12's interview.** With the coronary module's weights empty, no module
known to us puts two scales in one `weight` column, so RM92's premise has no case against it and the fork would be
asked over a hypothetical. **Unparks when** a module authors `weight` on two scales, or its author says they want to
and cannot. Either can happen with this unbuilt (just-dna-curation did exactly that, stating it in `weighting.note`),
so the gate is honest (the gate audit has its row). If it unparks, the recommendation above stands: option 1.

**Residuals** none yet.

## RM510 — a local FASTA read whose proxy was rebuilt meanwhile is discarded and pinned unread with a misleading reason

**Severity** low · **Status** open — **a minor, parked until a real run hits it** (a known issue of 0.11, review round 1's G1, older
than 0.11; placed by the pm 2026-12-07, filed before the 0.11.0 cut) · **Owner** enricher (the sequence proxy and the
local FASTA read) · **Motivating case** 0.11 review round 1, G1 (Grok; read, not run) · *related* RM385, RM479, RM480

**What was seen.** With two threads reading and the FASTA replaced mid-run, a read whose proxy was rebuilt meanwhile is
discarded, and the interval is pinned unread for the rest of the run with a reason that does not describe what
happened. In 0.10.0 since RM385; RM479 changed only the pin's value. Found by reading, not yet run.

**Direction.** Reproduce it first (two threads, a FASTA swapped between them), then either retry the read against the
rebuilt proxy or withhold it with a reason that says the reference changed during the run.


**Parked (the pm, 2026-12-10).** It needs two threads reading and the FASTA replaced on disk between them, found by
reading and never run; the audit rule parks a finding no real run plausibly reaches. **Unparks when** a run reports a
FASTA read discarded mid-run, or the roadmap is empty. Either can happen with this unbuilt, so the gate is honest
(the gate audit has its row).

## RM524 — two hand-kept rosters: the clin_sig miss reasons and the carried warning codes

**Severity** low · **Status** open — **a minor, parked** (0.12 review round 1, class O5; parked by the pm,
2026-12-11) · **Owner** enricher (`clinical`), compiler (`CARRIED_WARNING_CODES`) · **Motivating case** 0.12 review
round 1 (Opus, by grep) · *related* RM518, RM515, `@registry-completeness`

**What was seen.** `_misses_detail` lists the `_MISS_*` reasons as a literal tuple. `rsid_served_without_placement`
is not in `CARRIED_WARNING_CODES`, and no compiler path emits it into `warnings_summary`: its old-reader break is
listed in INTEGRATION_0_12 but unreachable today. 0.12 review round 2 (OP4, Opus, ran, with `studies.csv` before
lap 1) found the same of `rsid_currency_disagrees`: emitted by the enricher only (identifiers.py ~587, ~641), in no
lap's `warnings_summary`; placed here by the pm, 2026-12-12.

**Parked until** a warning code goes unreported in a real run, or the roadmap has nothing else open.

## RM530 — an empty SPDI writes the dbSNP row with no alleles, and the clin_sig plan calls it coordinate-less

**Severity** low · **Status** open — **a minor, parked until NCBI serves a new dbSNP build** (0.12 review round 2,
class OP3, a known issue; placed in 0.13 by the pm, 2026-12-12, then parked the same day after a trial) · **Owner** enricher (`enrich/orchestration`, `clinical`) · **Motivating case** 0.12 review round 2
(Opus, ran on a fixture; whether real esummary records carry `chrpos` without `spdi` is unverified) · *related*
RM515, RM528 (a hint for a bare `chrpos` has no alleles either), `@identity-whole-or-none`

**What was seen.** With an empty `spdi`, `_resupported_loci` (orchestration.py ~228) places the dbSNP row from
`chrpos` alone, `chrom` and `start` with `ref` and `alts` None, and Ensembl's alleles are dropped. `_plan`
(clinical.py ~391-395) then counts the row among those that "had no resolved coordinate to ask about", though it has
one.

**Direction.** First measure whether NCBI serves such records (a sample of esummary records for re-supported ids).
If it does: keep the alleles another link answered at the same position, or write no dbSNP placement, and let the
clin_sig plan tell a coordinate without alleles from no coordinate.

**Measured, then parked (the pm, 2026-12-12; a subagent through `EutilsClient`, scripts kept outside the
repository).** Of 8,523 records eutils served, none had `chrpos` without `spdi`, nor the reverse. The sample was 5,000
ids from the lane's `unsupported.parquet` (half with an archived placement, half without), 6,000 random ids, and 500
ClinVar indel, MNV and multi-allelic ids. 3,497 records were placed, among them 344 delins, del, ins and mnv records
and 733 with several SPDIs. Every one of them carried both fields. RM515's ~2,400 records never split either. **The
population the code serves is empty today.** einfo reports dbSNP's current build, every served record says
`upd_build: 157`, and the lane is `dbsnp_157`. A re-supported id exists only once eutils runs ahead of the lane,
and 0 of the 5,000 came back placed. So no real run reaches `_resupported_loci`'s chrpos-only arm now, and nothing
shows that NCBI ever serves that shape.

**Parked, the pm (2026-12-12)**, under the maintainer's rule for audit findings: "for once per known universe scenario
defer to 'when roadmap is empty/someone steps on this defect'". **Unparks when** eutils serves a dbSNP build newer
than the installed `dbsnp_history` lane and a sample of re-supported ids shows a `chrpos` without `spdi`, or a real run
writes a dbSNP row with no alleles, or the roadmap is empty.

## RM533 — `clinpgx_draft` skips a three-base deletion ClinPGx spells `del` beside its own reference allele as a lengthless structural allele, and the skip names no rsID

**Severity** medium · **Status** open — **a patch**, decided, for the skip warning's words and its rsIDs, **built on `main` 2026-12-12, uncut** (triage-built); drafting the rows **a minor,
not before the even minor after 0.12**, spelling decided by the pm's probe (below), waiting on the two items it found, RM536 (placement at a mirrored site, 0.13) and RM537 (`event_profile`'s symbolic guard, a patch) (proposed by triage 2026-12-12; sized by the pm, 2026-12-12) · **Owner** enricher (`clinpgx_draft._symbolic_types`, the
skip warning) · **Motivating case** S193 in CONSUMER_SUGGESTIONS_HISTORY.md (just-module-creator, 2026-12-12, on
0.10.0, snapshot `clinpgx_2026-08-05`) · *related* RM5, S44, `@symbolic-alleles`

**What was seen.** `draft_from_clinpgx` for `CFTR,MT-RNR1` keeps 7 of rs113993960's (F508del) 21 annotations, the
`CTT/CTT` ones. The 14 carrier rows (`CTT/del`, `del/del`) are the whole of *"14 annotation(s) skipped: naming a
structural allele (del/ins/dup) … ClinPGx publishes none [length]"*, while the kept rows compare against "the CTT/del or
del/del genotypes" the draft does not hold.

**The cause (read on `main`, 2026-12-12).** `_symbolic_types` matches the token `del` whatever stands beside it, so a
deletion whose deleted bases are in the same cell (`CTT/del`), or are the record's reference allele that a sibling cell
spells (`CTT/CTT` beside `del/del`), skips as an SV of unknown length would. The warning counts and names no rsID, so an
author cannot tell every carrier row of the commonest CF variant went.

**Direction.** The patch: the skip names its rsIDs with a count each, and says "a deletion whose length ClinPGx does
not state" rather than "a structural allele". Drafting these rows is a separate question for the pm: which spelling the
compiler applies at this site (`<DEL:3>`, which validates on 0.10.0, against a sample's padded `ATCT>A`, or a
nucleotide spelling from the record's anchor, which needs the reference base before `CTT`) is unmeasured, and a new
drafted row changes what the pass writes.

**A recorded refusal stands in front of part (a).** S44 (0.6.4, CONSUMER_SUGGESTIONS_HISTORY_0_6.md) kept these rows
skipped on purpose: "ClinPGx publishes no length, and a lengthless symbolic allele is a rule the compiler drops", with a
test that lets this pass decline what `PharmVariantRow` would accept ("the converse stays allowed — that is what keeps
`del/del` skipped deliberately"). S193 adds a fact S44 did not weigh: for this record the length is in the same cell
(`CTT/del`) or in the sibling annotation's `CTT/CTT`. Drafting the rows reverses S44's reasoning for that case, so it is
the pm's call with S44 read, not part of the patch. Parts (b) and (c) touch only the warning and do not move it.

**Sized (the pm, 2026-12-12).** The warning half is a patch on `main`, now. Drafting the rows is no desk fork yet:
S44's refusal rested on "ClinPGx publishes no length", a premise this record does not meet, so where the length is
in the cell or its sibling the refusal does not reach it. What is open is the spelling, and that is measured, not
asked: the pm probes it (both spellings compiled at this site and matched against a sample's padded `ATCT>A`), then
the rows ride the even minor after 0.12, a feature that changes what the pass writes. A lengthless `del` with no
length anywhere in the record stays skipped, as S44 decided.

**Probe (the pm, 2026-12-12, measured at `a117005f`, snapshots `clinpgx_2026-08-05` and Ensembl
`2026_07_13-vep116.0`, local GRCh38 FASTA).** S193's counts reproduce (21 annotations: 7 × `CTT/CTT`, `CTT/del`,
`del/del`; 7 kept). The FASTA puts `CTT` at 7:117559592-94; the left-normalized event is `7:117559590 ATCT>A`
(`sequences.left_normalize` maps `TCTT>T`@591 onto it). Ensembl files **two** events under rs113993960 at 117559590:
this deletion and the TCT duplication (`A>ATCT`). Three spellings of the carrier rows were added to a real CFTR draft
and run through enrich, validate and compile in both modes, with and without the FASTA: A `<DEL:3>`, B anchored in
ClinPGx's frame (`T/TCTT`, `T/T`), C left-normalized (`A/ATCT`, `A/A`), each with the shipped `CTT/CTT` sibling kept
and respelled. A consumer holding `chr7 117559590 ATCT A` (0/1 and 1/1) was matched by CONSUMING.md's paths only.

- **Every arm compiles in both modes, drops nothing, and the shipped `CTT/CTT` rows are byte-unchanged** when not
  respelled (respelling moves `content_signature`, so it is not done).
- **No arm is reachable by coordinate or `vrs_id`: the rows are never placed.** With two loci at one position,
  every spelling (and today's `CTT/CTT` rows) is non-False at both, so `chrom`/`start`/`ref`/`alts`/`vrs_id` stay null
  ("7 of 261 row(s) have no chrom+start" today, 21 of 275 with the carriers). `placement_verdict=same_event` on the
  deletion locus is not consulted by the positional fill.
- **On the genotype cell alone:** A is undecided everywhere (no false claim, no true one); B matches the het only by
  reduction and its hom is undecided; C matches het and hom raw, but **also matches the duplication's het** (`{A, ATCT}`
  is one set for both events, RM449's direction-blindness on the consumer side). Authoring the coordinate (`ref=ATCT`)
  places all 21 rows, yet `alts` stays null, so the documented `chrom:start:ref:alts` join still cannot complete.
- **`event_profile(['<DEL:3>','CTT'])` returns `{3, 7}`** (checked by the pm): it counts the token's characters, so a
  consumer following CONSUMING.md gets a confident "different variant" for arm A. `hosting_verdict` has the RM5 guard;
  `event_profile` lacks it.

**Decided from it (the pm, 2026-12-12).** The spelling is C, the deletion locus's own strings as Ensembl and a
left-normalizing caller write them (`A/ATCT`, `A/A`), the sibling `CTT/CTT` left as shipped: it is the only spelling
that decides zygosity on a raw compare, and the drafter (enricher tier) can read it off the Ensembl snapshot without a
FASTA. A is rejected (never matches anything a consumer holds), B rejected (needs a reference to become C anyway).
**The rows do not ride the even minor after 0.12 on their own:** drafted today they would land unplaced and match the
duplication's carriers by genotype. They wait on two new items, which the lead files: (1) a pharm_variants row whose
rsID has a mirrored insertion and deletion at one position places on the locus `placement_verdict` names
`same_event` (a minor; the shipped `CTT/CTT` rows are unplaced today), and (2) `event_profile` returns `None` for a
symbolic member, as `hosting_verdict` does (a patch). RM533's warning half is unaffected.

**The warning half, built (triage, 2026-12-12).** The skip now reads, on the 2026-08-05 snapshot's CFTR draft, *"14
annotation(s) skipped: naming a deletion whose length ClinPGx does not state (rs113993960 ×14)"*, then the RM5 sentence
as before; rsIDs commonest first, ties by id, ten named and the rest counted (182 rows over 42 rsIDs on a
whole-database draft). Tests on F508del's real records, red on the old words. The rows are still skipped; this item
stays open for them.

## RM544 — the three packages are not type-checked, so `Any`, unhinted signatures and warnings ship unseen (D7)

**Severity** medium · **Status** open — **a minor, 0.13** (filed by the lead 2026-12-14 on D7; placed in 0.13 by the
person's D7) · **Owner** format, compiler, enricher · **Motivating case** D7 · *related* RM543, D6

**What is wrong.** CI runs `ruff` only, and nothing type-checks `src`. The pm measured `mypy --strict` (no plugins) on
`main`, 2026-12-14: **1,724 errors in 161 of 211 files**, by package 615 format, 144 compiler, 965 enricher; led by
`arg-type` 579, `type-arg` 475, `dict-item` 137, `attr-defined` 107, `call-arg` 104, `no-untyped-def` 70. About 170
lines name `Any`. D7, the person: "no yelows/warnings was my shipment rule for code quality".

**The fix.**
1. A strict static type check in CI before the tests, over the three `src` trees: mypy `--strict` with the pydantic
   plugin (it may clear part of the `call-arg`/`arg-type` count, since pydantic constructors are what it types), no
   `Any` (`disallow_any_explicit`, `disallow_any_expr` where workable, and an `Any` import refused), every signature
   hinted. No baseline file (D7).
2. No lint or runtime warning ships: the suite runs with warnings as errors once green.
3. Built per package, smallest first, so each lands green on its own: compiler, then format, then enricher. RM543's
   gate (D6) is the first slice, already in 0.12.
4. CLAUDE.md states the shipment rule.

**Estimate.** About 25 to 35 hours of build: compiler 3 to 4, format 8 to 10, enricher 14 to 20, re-measured after the
plugin is on. A pass may split it into three items at the 0.13 start.

**Built (2026-12-22, on the `0.13` branch).** Slices 1 to 3 are built. Strict mypy with the
Pydantic plugin and `disallow_any_explicit` passes on the compiler, format and enricher packages.
All three ship `py.typed`. The compiler checks every row when recovering a table's model, even
under `python -O`. The generated format schemas are unchanged. The enricher now uses public
names for placed withdrawals, their warnings, build restamping, the table roster, bin groups and
decoded snapshot releases. The compiler keeps the old `_TABLE_KINDS` import for the marketplace.
The enricher checks each cache provisioner against its lane’s call signature and skips blank
chromosomes when matching PubMind positions. The suite's warning filter is now `error` for every
category, not only `DeprecationWarning` (fix item 2); it failed four tests in `test_module_subjects.py`
that left CSV handles open, now read whole. CLAUDE.md
states the shipment rule (item 4). RM544 leaves the plan.

**Residuals** RM642, CPIC's live per-gene activity-score map against the snapshot's single-gene score;
RM643, `placement.locus_key` turning a missing cell into the text `None`; RM644, the hand-written
AlphaGenome Atlas protocols against protoc's generated stubs; RM645, the two empty dictionaries in
`test_group_requires_a_known_kind` compared by one chained `==`; RM646, a wrong-shaped 200 reaching a client's
caller as `TypeError`. Not items: the `draft_rows` import red against the format floor clears when the cut moves the
floors, and the async HTTPX executor-shutdown warning did not reproduce.

## RM545 — the key spellings RM543's sweep left: a DOI's case and a CURIE's form in `content_signature`, and a draft's pmid key

**Severity** low · **Status** open — **a minor, 0.13** for part 1, a patch on `main` for part 2 (filed by the lead 2026-12-14 as
RM543's residual; sized by the pm 2026-12-16, below) · **Owner** format, compiler · *related* RM543, D5

1. **`content_signature` hashes a `gene`, a `doi` and a `trait_efo_id`/`disease_id` as spelled.** A gene: the keys
   fold its case, but HGNC symbols are mixed case (`C9orf72`), so upper-casing it, as RM543 first did, moved a
   correctly spelled module's identity, and was reverted before the cut (2842eb91); folding needs an HGNC-canonical
   spelling (a symbol table), not a case rule. The keys fold both (a DOI
   through `doi_key`, a CURIE through `keys.key_curie`), but the signature cannot fold them without moving published
   signatures: two reference modules write a DOI with capitals, and the reference corpus writes `MONDO:` with a colon
   and `EFO_` with an underscore. Folding needs an identity spelling per kind that keeps today's signatures, or a
   declared corrected derivation that moves them; the measured cost decides which.
2. **A draft decides a `studies.csv` row's sameness on its raw `pmid`** (`draft._CORE_DUPE_KEYS`), while the compile
   groups the same rows by `spec.citation_key`, so `[PMID: 1]` beside `1` is two rows to a draft and one to the
   compile. Key the draft through `citation_key`.

**Sized (the pm, 2026-12-16, unattended): part 2 a patch on `main`, the first after 0.12; part 1 in 0.13, a declared
corrected derivation; the gene fold not taken.** Measured on `cut/0.12` (scratch scripts, not kept):

- **Part 2 loses rows today, not only spellings.** Through `draft.append_rows`, `[PMID: 30642433]` then `30642433`
  on one rsID appends both (the compile then warns `duplicate_study_citation`). Two different preprints on one rsID
  (`pmid=NONE`, two DOIs) key alike, so the second reads `differs` and is dropped; one preprint written as a bare DOI
  and as a doi.org URL reads `differs` too. Keying the draft's `StudyRow` sameness through `spec.citation_key`, as
  the compile's duplicate check does, fixes all three. No surface changes, so a patch; it rides with RM569.
- **Part 1, no spelling keeps every signature.** The reference corpus writes both `EFO_` (168 cells) and `MONDO:`
  (40), and both separators for MONDO, OBA and HP. Hashing each CURIE cell as `keys.key_curie` writes it
  (`PREFIX:accession`, tokens sorted) and each DOI as `spelling.doi_key` moves **7 of 24** reference signatures
  (`grch37_build`, `hirisplex`, `hla_alleles`, `htt_repeat_expansion`, `longevity_studies`, `metaprs_cad`,
  `model_organisms`); the `_` form moves a different 7, and the DOI fold alone moves 1 (`hla_alleles`). So the
  signature takes the keys layer's own spelling, which makes the key and the identity one canonical shape (D5), and
  the move is a corrected derivation (Principle 3): 0.13 ships it with the moved set named in its upgrade note and
  its release records, re-measured at the cut. Rejected: a per-prefix majority spelling, which keeps more of
  today's signatures but is a statistic of this corpus, not a rule a second author can follow.
- **The gene fold stays out.** HGNC symbols are mixed case (`C9orf72`), so no case rule is canonical, and the
  canonical spelling needs a symbol table the format tier does not hold offline. Parked inside this entry: it
  unparks when such a table is readable without a network in the compile path, or a consumer reports two modules
  that differ only by a gene's case.

**Built (2026-12-16, on the `main` branch).** Part 2 is built for the first patch after 0.12.0.
Full study drafts and the hints duplicate check group rows by variant and `spec.citation_key`.
Partial study drafts use the record's own citation when matching on `pmid`. Reports retain the
incoming spelling, and re-drafting equivalent citations preserves the authored bytes. Part 1 stays
open for 0.13.

**Built (2026-12-22, on the `0.13` branch).** Part 1 makes `content_signature` hash a DOI through
`spelling.doi_key` and every column in `keys.CURIE_COLUMNS` through `keys.key_curie`, including
`phenotype_id` under D5. Only the dump changes. The compiler comparison found the same seven
reference modules as the sizing run. The 0.13 upgrade note names them under corrected derivations.
Gene symbols keep their case. Part 2 is unchanged.

**Residuals** RM650, the gene fold, parked under the conditions above. For two rows of one variant citing the same work, a run
tested pairs where both rows gave different values for `statistical_test`, age band, stratum or
`phenotype_class`. In each case validation accepted the authored pair without `duplicate_study_citation`.
The full draft reported `differs` and kept only the first row, and the hints lint flagged the second
authored row as a duplicate. Filed as RM571. Reporting a repeated partial key within one batch is tracked separately by RM562.

## RM549 — two reverse-path edges where a reverse-only copy's D13 replay differs from the online run

**Severity** low · **Status** open — **a patch, built on `main` 2026-12-16, uncut** (one docs sentence; RM547's residual,
filed by the lead 2026-12-14; decided by the pm 2026-12-16, below) · **Owner** compiler, enricher · *related* RM547, RM546, D13

RM547 gives `rsid_status` and `fetched_at` a parquet home, so a reverse-only copy of a module replays D13's dated
reminder offline. Two edges remain where it does not match the online run:
- **A recorded `live` answer is re-judged.** Under the decided scope (only a non-`live` status keeps a locus), a
  `live` observation rides only a locus something else keeps. A reverse-only copy whose locus was withheld has no
  recorded answer, so an offline run judges the id from the dbSNP history snapshot and may warn where the online run
  did not (the pm, 2026-12-14, choosing RM547's option B).
- **A withdrawal recorded only on an unpositioned sibling row is lost.** When a key's positioned row carries the
  placement and a separate evidence row with no locus carries the withdrawal, the parquets have nowhere to put the
  second, and reverse drops the reminder (measured by RM547's build: one warning before reverse, none after). The
  compiler reference states the boundary.

Either both edges are accepted and documented as the reverse path's limits, or each gets a carrier; the pm decides.

**Decided (the pm, 2026-12-16, unattended): both edges are accepted as the reverse path's limits; neither gets a
carrier.** Measured on the reference corpus at `cut/0.12`: of 970 recorded `live` rows, none is an rsID the dbSNP
history lane lists unsupported, so edge 1 has no case to re-judge; no key mixes a positioned row with an
unpositioned one, and the enricher writes either the positioned loci or one `not_found` row per subject, so edge 2
arises only from a hand edit or rows carried across runs. A carrier for edge 1 is the option RM547 rejected (every
`live` locus kept, so each routine re-enrichment moves the bytes); one for edge 2 means an unpositioned locus in a
struct whose contract is positioned loci only, which RM451's `[]` reading rests on. COMPILER.md already states edge 2
(§ reverse, "a withdrawal recorded only on an unpositioned sibling"); **left: one sentence there for edge 1** (a
withheld `live` answer is re-judged offline from the history snapshot and may warn where the online run did not), a
patch on `main`, docs only. Closes `done` when that sentence lands. Unparks if a real module hits either edge.

**Built (2026-12-16, on the `main` branch).** The sentence for edge 1 is in COMPILER.md § reverse, beside edge 2's. No code
moved.

**Residuals** none

## RM551 — a bound Catalog score is fetched live on every materializing run; no PGS cache lane holds it

**Severity** low · **Status** open — **a minor, the even minor after 0.12** (RM542 piece C2's residual, filed by the lead 2026-12-14; sized by the pm 2026-12-15)
· **Owner** enricher · *related* RM542, RM163

RM542 C2 materializes `catalog_score_terms.csv` from the Catalog's harmonized file over live HTTPS, per score, with
no cache lane (`@a-cache-lane-has-three-stages-and-a-list-cannot-say-which-are-missing`). An outage of
`ftp.ebi.ac.uk` therefore withholds every bound score (it did, 2026-12-14 07:16 UTC onward, for HTTPS while HTTP
answered). The lane was left out of 0.12 on purpose: a score's own terms are often `academic_research_only`, so a
published mirror is a licence question per score, not a build step. The item decides whether a local-only lane
(never published) is enough, and if a published one is wanted, which scores' terms permit it.

**A source already exists (the pm, 2026-12-15, the person: "See how just_prs solves it").** just-prs reads the same EBI HTTPS path (`ftp.py`, `PGS_FTP_BASE`) and, first, its own HuggingFace mirror `just-dna-seq/pgs-catalog`: one spec-parsed parquet per score at `data/scores/<id>_hmPOS_<build>.parquet`, the Catalog header kept as parquet metadata (`pgs_catalog_header`), CC BY 4.0 on the card, 5,371 files, last modified 2026-10-27 (HF API, read 2026-12-15; PGS002262 and PGS000007 both answer 200). This lane may read that mirror rather than build its own, the enricher already holding `huggingface-hub`. What it must settle first: the mirror is just-prs's parse, not the Catalog's bytes, so `jdf1` over its terms must equal `jdf1` over the EBI file for the same score (a test on a handful of scores, the multi-allelic PGS000007 among them); the mirror's release lags the Catalog's, so the lane names the mirror's date beside the score; and the card's CC BY 4.0 is just-prs's statement over the Catalog's own terms, which the licence row still states per score.

**Residuals** none yet.


**Sized (the pm, 2026-12-14):** the even minor after 0.12, with RM552 as one seam (offline input for a bound Catalog score). The materialized table is a derived sidecar, so an offline compile already works on it; only re-materialization needs the network. A new cache lane is a feature, so tic/tac sends it to an even minor.
## RM552 — an air-gapped author cannot bind a Catalog score from a file they already hold

**Severity** low · **Status** open — **a minor, the even minor after 0.12** (RM542 piece C2's residual, filed by the lead 2026-12-14; sized by the pm 2026-12-15)
· **Owner** enricher · *related* RM542, RM551

C2 reads a bound score only through the REST record's harmonized URL. An author with the harmonized
`<id>_hmPOS_<build>.txt.gz` on disk (downloaded elsewhere, or the only copy an air-gapped machine has) has no way in.
The item adds a local-file input to the materializer, read by the same parser and the same refusals, the file's
`.md5` checked where it is beside it and its absence stated in the verification record otherwise.

**Residuals** none yet.


**Sized (the pm, 2026-12-14):** the even minor after 0.12, beside RM551: a local harmonized file is the air-gapped half of the same seam.

## RM555 — no cache lane holds per-tissue eQTL effects, so a consumer cannot say which gene's expression a variant moves

**Severity** medium · **Status** open — **a minor, proposed** (proposed by triage 2026-12-14, from S199; the pm sizes it)
· **Owner** enricher (a lane in `CACHE_LANES`, its builder, `locations`) · **Motivating case** S199 in
CONSUMER_SUGGESTIONS_HISTORY.md (just-dna-lite's lead, 2026-12-14: its report's expression half, waiting on its own
RM19; longevity-loci's survey found 95 of 171 Longevity Map variants with a significant GTEx v8 association and 23 not
in GTEx) · *related* RM238, RM333, RM408, RM239

**What was asked.** A lane like `ensembl` that a consumer reads at report time, by GRCh38 `chrom, start, ref, alt`:
per tissue, the significant variant–gene pairs with `gene_symbol`, `gene_id`, `tissue`, `slope` (on GTEx's alternate
allele), `pval_nominal` and the release, pulled and attested like the other lanes, its licence stated. No module table
and no change to the format: just-dna-curation and longevity-loci agreed the consumer computes it, the same way for
every module, labelled as measured.

**Not RM238.** RM238 is a module table, `eqtl_effects.csv`, parked until "someone who needs a per-tissue eQTL answer"
appears. S199 needs the answer and declines the table, so RM238's gate is met by the need and not by the shape, and
it stays parked; a dated note there points here. What carries over is RM238's first step: before a lane is designed,
measure the bulk artifact and read its terms (`@probe-the-real-file`).

**What is already on disk (measured for RM333, `probes/LANES_0_8.md` §1.4, §1.7).** The `opentargets` lane's build
reads Open Targets' `credible_set` dataset, and that dataset holds **1,718,748 eQTL credible sets** beside 1,519,507
GWAS ones (plus sQTL, tuQTL, sc-eQTL and pQTL). Their studies are split per gene and biosample, and `GTEx-v10` alone
has 1,933,030 study rows. Each member variant carries `beta`, `standardError`, a p-value and a posterior. The builder
keeps GWAS sets only (`opentargets_build.py`: "Credible sets and members are kept for GWAS studies only"), so the
eQTL half is downloaded and dropped. Two routes follow, for the pm:
- **(1) Widen `opentargets`**, keeping molQTL credible sets with the study's gene and biosample. One lane and one
  licence (CC0, `terms=None` today), the reduction rule that re-parked RM238 on 2026-11-04. It costs size (the lane
  is ~5.5 GB now) and gives a different object: fine-mapped credible-set members, not every significant pair, from
  GTEx v10 and the eQTL Catalogue's studies rather than GTEx v8.
- **(2) A new `gtex_eqtl` lane** from GTEx's own files, the reporter's shape. It gives the significant pairs as GTEx
  publishes them. It costs a new source, a new licence to read (GTEx's open-access summary statistics, terms not yet
  read here), its weight unmeasured, and a choice of release: the reporter names v8, and Open Targets already carries
  v10.

**What either route must settle.**
- **Not tested is not none.** A table of significant pairs, or of credible sets, cannot tell a variant nobody tested
  from one tested with no association. The lane needs the tested set (per tissue, or GTEx's variant list with its
  per-tissue rule), or it reports only positives and says so as a field, never as an absence (`@unreachable-not-absent`,
  `@a-cache-lane-has-three-stages-and-a-list-cannot-say-which-are-missing`).
- **The allele a slope is on.** GTEx's slope is on its ALT; a consumer turns it to the module row's effect allele.
  The lane keeps the source's allele and says which one, and nothing fills an allele it did not state
  (`@unknown-effect-allele`).
- **Placement by the alleles, not the id.** GTEx's `variant_id` (`chr1_13550_G_A_b38`) and Open Targets' are joined by
  their allele columns, as `opentargets_build` already does, and indels by the reader's trim
  (`@snapshot-pipe-alt`).
- **Tissue names.** Kept as the source spells them, and as an ontology term (UBERON) where the source gives one.
- **The lane's checklist**, `docs/CACHE_SURFACE.md`, every line with its test.

**Sized (the pm, 2026-12-14): the even minor after 0.12, a probe first, the route chosen by what it measures.** A new or widened cache lane is a feature, so tic/tac sends it to an even minor; it changes no format surface, so 0.12 owes it nothing. Neither route is picked on paper, because the two give different objects and the deciding fact on each side is unmeasured. The probe (the pm's, unattended, before the even minor opens) answers four things and is filed under `docs/probes/`: (a) the size of the molQTL half of Open Targets' `credible_set` kept with gene and biosample, and whether any Open Targets dataset says which variants a study tested; (b) GTEx's open-access terms, read whole, and the size of its significant-pairs files and of the per-tissue tested-variant set, for v10 beside the reporter's v8; (c) the reporter's 171 Longevity Map variants placed against both, so the coverage difference is a number; (d) which route can tell not-tested from none (the first must above). **Default after the probe: route 1**, widening `opentargets`, unless the probe shows it cannot say tested-and-null for the reporter's variants and GTEx can, at a size and under terms the lane can hold; then route 2, on v10, with v8 only if its terms or the reporter's comparison need it. A result where each side loses something the consumer named goes to the desk with both numbers.

**Probe (the pm, 2026-12-15, `docs/probes/RM555_EQTL_LANES.md`): each route loses something the consumer named, so the route is on desk [#816](https://github.com/fogbank-isles/desk/issues/816), default route 2 on GTEx v8.** No Open Targets dataset records what a study tested, so route 1 cannot say tested-and-null for any variant; widening it costs ≈0.74 GB (eQTL) to ≈1.34 GB (all molQTL), inferred from three parts. GTEx v8's tested set rebuilds offline from open files (the MAF ≥ 0.01 variant list and the eGenes files, ±1 Mb of the TSS; `num_var` reproduced for all 1,207,976 gene×tissue rows), at 1.43 GB of significant pairs plus 186 MB; v10's does not, so the sizing's fallback to v10 fails the first must. Of the 171 Longevity Map variants: route 1 answers 73, route 2 on v8 answers 97 significant, 36 tested-and-null, 38 untested. GTEx publishes no named licence (commercial use unknown: warns, never gates) and asks a redistributor to say the data is not the most current (v11 exists). Placed by alleles, 3 of S199's "not in GTEx" variants are present, so the reporter's rsID keying undercounts.

**Decided (D19, 2026-12-15, desk #816 answered "2"): route 2, a new `gtex_eqtl` lane on GTEx v8**, in the even minor
after 0.12. It holds the significant pairs per tissue and the tested set rebuilt from the v8 MAF ≥ 0.01 variant list
and the eGenes files, so a reader answers significant, tested-and-null or untested. Its licence row carries GTEx's
acknowledgement sentence and the "not the most current data" notice, with commercial use unknown. The "must settle"
list above and `docs/CACHE_SURFACE.md` bind the build; nothing waits on the person.

**Meanwhile.** just-dna-lite's report shows Ensembl's prediction only, as S199 says; nothing here changes that until
a lane ships.

## RM560 — after one edited cell on a drafted table, a cross-check counts every row still as drafted as an independent comparison

**Severity** medium · **Status** open — **a minor, 0.13, decided** for its minor half (proposed by triage 2026-12-15, from S205; sized by the pm 2026-12-15, below)
· **Owner** enricher (`drafting.drafted_unchanged` and its three callers: `clinical.tautology_reason`,
`clinpgx.enrich_clinpgx`, `pgx`'s CPIC leg) · **Motivating case** S205 in CONSUMER_SUGGESTIONS_HISTORY.md
(just-module-creator, 2026-12-15, its finding F228) · *related* RM73 (the digest), RM123 (a record that cannot say what
it compared)

**The defect, reproduced.** Offline on `main`, 2026-12-15: `draft_pharm_variants` for CFTR (261 rows, ClinPGx
snapshot at `/data/just-dna-cache/clinpgx`), then `enrich_clinpgx`: `compared 0`, skipped as a tautology. One cell moved
(rs121908755 + ivacaftor, `evidence_level` 1A → 3): `compared 261`, one conflict. The skip is one conjunction over the
whole table (this release **and** `drafted_unchanged`), and `draft_digest` is one hash over the sorted projection. One
moved cell makes it `False`, the leg runs over every row, and the 260 rows still as the drafter wrote them are counted as
compared against the release they were copied from. The record's `subjects` then states 261 comparisons where one is
independent, and it loses the `self_consistent` label. The CPIC and ClinVar legs have the same shape.

**Both asks need the same new record.** The reporter offers a per-row skip (ask 1) or a count only, `drafted_copies`
(ask 2). Ask 2 is not cheaper: a single table digest cannot say which rows moved, so neither can be computed without
a per-row record of what the drafter wrote. Once that exists, ask 1 gives ask 2's count for free.

**RM73's "column, never row" does not refuse this.** `@draft-digest` refused a *whole-row* hash because `genotype` is
a stub the author must fill, so a row hash never matches. A per-row digest of the *projection* (the provider's identity
plus checked columns, what `draft_digest` already hashes, one entry per row instead of one over all of them) leaves the
stub out and keeps that reason intact.

**Repairs, for the pm.**
1. **Per-row record** (a minor): the drafter records one digest per projected row (where it lives, a `SourceRow` cell or
   a sidecar, is the design question; the authored layer is the dear one). A leg skips the rows whose projection is
   still recorded and compares the rest; `subjects` counts independent comparisons, and the result carries the number of
   rows skipped as copies. A new field on the record or result is an old-reader break under `extra="forbid"`.
2. **Text in the record's `detail`** (a patch half, if the pm wants one now): where the licence row names this release
   and the digest moved, `detail` says the count includes rows still as drafted, number unknown. It moves
   `verification.json`'s bytes for the affected modules only.

**Meanwhile.** just-module-creator 0.48.34 says in `next_step` that a post-edit count includes the drafter's copies.

**Sized (the pm, 2026-12-15): repair 2 a patch on `main` now, repair 1 in 0.13.** The per-row record lives in a derived place (a sidecar the drafter writes, half cost), never as an authored cell (P9: the authored layer is the dear one); where exactly is the lead's. Its new record or result field is an old-reader break named in INTEGRATION_0_13.

**Repair 2 built 2026-12-15, uncut** (triage): `drafting.drafted_copies_note` writes the sentence where every
`annotation` licence row names the release the check read and the digest has moved, and the ClinVar, ClinPGx and CPIC
records append it to `detail`. Tests: the ClinVar drafted-panel test, `test_an_edit_after_a_draft_says_the_count_includes_copies`
(ClinPGx, red on the old code) and its other-release control, the CPIC record, and the helper's arms. Repair 1 stays open
for 0.13.

**Design of repair 1 (the lead, 2026-12-22, after a critic's read).** The per-row record is a new machine-written
sidecar, `draft_rows.csv` (`source`, `dataset`, `row_digest`), local only: outside every signature and outside
`_DERIVED_FILES`, so a downloaded or reversed module has none and checks as today. A drafter writes it after the append
returns, beside `stamp_draft_digest`, from the multiset of projections the append added; it starts a record only where
the table's projection is established (no table, or `drafted_unchanged` true) and then seeds every existing row. Each row
answers copy, edited or unknown under the release the check read; where a record exists the per-row answer wins over
the table digest. Every caller of `drafted_unchanged` and `is_tautological_leg` moves to one function; the ClinVar leg
partitions rather than filters, because its comparison feeds the concordance sidecar. The verification record gains
`drafted_copies`, an old-reader break on every module a 0.13 enricher writes. **Rejected:** writing the record in the
table's `before_commit` hook (it fires before the rename and cannot know the rows written); a record that answers
`edited` for a row it never saw (it would compare every untouched row of a module drafted before 0.13 and widened
after); and no record at all, a row counting as a copy when its cell equals the snapshot (RM73's deleted bucketing,
paying for the lookup the skip exists to avoid, with `subjects == findings` by construction).

**Done when** the S205 reproduction's record, after one moved cell, states one independent comparison and 260 rows
skipped as copies, and an untouched module still skips as a tautology. A test drafts, moves one cell, and reads both
counts off the record, offline.

**Built (2026-12-22, on the `0.13` branch).** Repair 1 records projected rows by source and
release in a local `draft_rows.csv`. ClinPGx and CPIC skip copies. ClinVar keeps its complete
comparison for concordance and counts independent loci separately. Both concordance legs use
row provenance for their skip. The optional `drafted_copies` counts rows and leaves a whole-leg
skip unchanged. No authored column or compiler input was added. A moved legacy table keeps the
whole-table fallback on that draft, and a seed cannot recover edits hidden by an earlier restamp.

**Residuals** none. A kill after the table's rename and before the record's leaves new rows unrecorded, so
they are compared: the safe direction for this record, chosen by design and stated in `_record_rows`.

## RM561 — the MITOMAP-miss drafter tells an author to rebuild a lane "if yours predates 2026-09-27", and no surface states when theirs was built

**Severity** low · **Status** open — **a minor, 0.13, decided** for its minor half (proposed by triage 2026-12-15, from S206; sized by the pm 2026-12-15, below)
· **Owner** enricher (`mitomap_draft`'s indel note, the `mitomap_miss` lane, `caches.LaneStatus`) · **Motivating
case** S206 in CONSUMER_SUGGESTIONS_HISTORY.md (just-module-creator, 2026-12-15) · *related* RM273 (the fix the note
dates), RM182 and RM303 (a lane printing a blank release)

**The defect.** `draft_panel_from_mitomap_miss`'s note on indel rows says to rebuild the lane "if yours predates
2026-09-27". `cache status` prints a blank release for `mitomap_miss`, `LaneStatus` has no `built_at`, and the date is
only in the lane's `release.json`.

**The date is also the wrong test.** This machine keeps an old copy, `/data/just-dna-cache/mitomap_miss.pre-0.7.3`:
`built_at 2026-09-27T00:27:01Z`, `builder_version 0.7.2`. It does not predate the date, and it was built before
RM273 shipped (0.7.3, 2026-09-27). `builder_version` answers the question the note asks; the date does not.

**Repairs, for the pm.**
1. **The note answers itself** (a patch, text only). The drafter already reads the lane's release
   (`read_miss_release`), so the note can state the `built_at` and `builder_version` it drafted from, in three arms:
   built by 0.7.3 or later (nothing to do), built earlier (rebuild), no builder version recorded (unknown, said so).
2. **The blank release** (a patch, proposed). `miss_dataset_label` already computes the lane's label
   (`mitomap_…+clinvar_…`), and the lane leaves the default `release_label`, which reads a `dataset` the builder never
   writes. Setting the lane's `release_label` to that function names the label for every miss lane on disk, the RM182
   class. It does not by itself answer the date question.
3. **`built_at` on `LaneStatus`**, and so in `cache status` (a minor, the reporter's ask): a new public field.

**Meanwhile.** `release.json` in the lane's directory carries `built_at` and `builder_version`.

**Sized (the pm, 2026-12-15): repairs 1 and 2 patches on `main` now, repair 3 (`built_at` on `LaneStatus`) in 0.13.** The note's three arms key on `builder_version`, never on the date.

**Repairs 1 and 2 built 2026-12-15, uncut** (triage). The note's sentence is `mitomap_draft._event_join_sentence`,
keyed on `builder_version` (0.7.3 or later, earlier, none or unreadable). The lane's `release_label` reads a stated
`dataset` first and otherwise `miss_dataset_label`, and `test_cache_lanes`' enumerated overrides now name it. Measured on
this machine's two lanes: the live one reads `mitomap_2026-11-24+2026-11-03+clinvar_2026-11-29` and "0.10.0 … compares
events"; `mitomap_miss.pre-0.7.3` reads "0.7.2, before 0.7.3 … Rebuild". Tests read both recorded payloads. Repair 3 stays
open for 0.13.

**Done when** the note, drafted from `mitomap_miss.pre-0.7.3`, says that lane was built before the fix by 0.7.2, and
from the current lane says nothing to rebuild. A test reads both from recorded `release.json` payloads.

**Built (2026-12-22, on the `0.13` branch).** Repair 3 adds `built_at` and `builder_version`
to `LaneStatus`. For a present lane both are read from `release.json` by the public
`read_release`, and both are `None` when the record cannot be read whole. The build first read the
label and the build fields in one pass by importing two private helpers of `just_dna_format.snapshot`
and restating three lanes' label rules beside them; the lead replaced that with the plain reader
(a second read of a small file, against a label rule stated twice). `cache status` prints the stated values before the size. The two recorded MITOMAP
increments show their respective builders, 0.7.2 and 0.10.0. Release labels and builders are unchanged.

**Residuals** none.

## RM562 — `append_partial_rows` reports a batch's own repeated key as `already_present` and drops its cells unread

**Severity** medium · **Status** open — **a minor, 0.13, decided** for its minor half (proposed by triage 2026-12-15, from S207; sized by the pm 2026-12-15, below)
· **Owner** compiler (`draft.append_partial_rows`) and enricher (`civic_draft`) · **Motivating case** S207 in
CONSUMER_SUGGESTIONS_HISTORY.md (just-module-creator, 2026-12-15, its finding F252) · *related* `@match-on-is-per-batch`,
`@multiplicity-is-a-finding`, S41 (ClinVar's own collapse, repaired provider-side)

**The defect, reproduced.** Offline on `main`, 2026-12-15, CIViC `civic_01-Nov-2026`, VHL into a header-only spec:
`variants.csv` 120 added, 218 `already_present`; `studies.csv` 309 added, 11 `already_present`. The reporter's numbers
exactly. `append_partial_rows` puts each accepted signature in `covered`, so a later partial of the same batch with that
signature is reported `already_present` and its cells are never compared. The module docstring promises `differs` when
cells disagree; this function never yields it, for a prior row or a repeat.

**The answer to the reporter's question: yes, every time.** All 218 variant repeats and all 11 study repeats differ from
the kept row, in `conclusion`: each is another CIViC evidence item (its id, level, significance) on the same variant,
and only the first in `ORDER BY ALL` order is written. Online, with the allele registry asked, 272 of 476 collapse, and
one also drops a second disease (`phenotype`, `trait_efo_id`). The ClinVar drafter has no in-batch repeats (SHOX 13,
BRCA1 2,852, HFE 13 candidates, none repeated), because S41 repaired its identity at the source.

**Repairs, for the pm (two sites).**
1. **The text** (a patch): the module docstring and `append_partial_rows` say what it does, that a key already covered,
   by the file or earlier in the batch, is `already_present` with its cells unread.
2. **The appender** (a minor): count a batch's own repeats apart (the reporter's `repeated_in_batch`), so
   `already_present` means a row the spec carried. A plain cell compare against a *prior* row is not proposed: the
   author fills `genotype` and `conclusion` names the release, so every re-draft would read `differs`.
3. **The provider** (the pm's call): CIViC folds a variant's evidence items into the one row it writes (every evidence
   id in `conclusion`), or writes them apart under a key that tells them apart. `@multiplicity-is-a-finding` says keep
   every record; dropping all but the first is the shape it refuses.

**Sized (the pm, 2026-12-15): repair 1 a patch on `main` now; repairs 2 and 3 in 0.13.** Repair 3's rule: no evidence item is dropped (`@multiplicity-is-a-finding`). Where a table's grain is the variant (`variants.csv`), the provider folds every evidence item into the one row it writes, each id in `conclusion`; where a table's key can tell the items apart (`studies.csv` by its citation), they are written apart. Repair 2's `repeated_in_batch` count then stays as the appender's guard for any provider that still repeats.

**Repair 1 built 2026-12-15, uncut** (triage): the module docstring and `append_partial_rows`' own say it compares no cells and never reports `differs`, a batch's own repeat included. Repairs 2 and 3 stay open for 0.13.

**Done when** a CIViC VHL draft into an empty spec reports no `already_present`, and none of the 218 evidence items is
dropped unseen. A test drafts it offline and reads the counts.

**Built (2026-12-22, on the `0.13` branch).** Repairs 2 and 3 separate a partial batch's own repeats from
keys already in the file and fold CIViC evidence before appending. Each variant and each rsID–PMID pair
keeps every eligible item in its conclusion and every distinct DOID. Variants retain all disease names.
The two fold counts measure additional items. The offline November VHL draft preserved all 218 variant
and 11 study repeats, with neither kind of match on the first lap. Partial matches still compare no
other cells, existing rows stay untouched and the separate full-row appender is unchanged.

**Residuals**: none.

## RM566 — `enrich_expression` fetches and holds a whole interval before it tests the row cap, so a run it will refuse costs the full query

**Severity** medium · **Status** open — **a minor, the even minor after 0.12: repair 2** (the pm, 2026-12-15: a new public reader is a
feature, and nothing waits on it); repair 1, a patch built on `main` 2026-12-15 by triage, shipped in the 0.12.0 cut (62f9664e) · **Owner** enricher (`atlas_client.AtlasClient`, `expression.enrich_expression`) · **Motivating
case** S210 in CONSUMER_SUGGESTIONS_HISTORY.md (just-module-creator, 2026-12-15, its finding F259) · *related* RM192,
RM194

**The defect.** `score_interval` follows `next_page_token` to the end and returns one tuple, and `enrich_expression` compared
`len(out)` with `max_rows` only after it. The reporter's two HFE queries reached 8.9 GB of resident memory about two
minutes in and were killed. Read from the code and shown with a stub of the RPC: 50 pages fetched for a run whose second
page passes the cap. The reporter's memory figures were not re-measured against the live service.

**Two repairs, kept apart.**
1. **The pass, a patch, built.** A private `_interval_pages` yields one page at a time, `score_interval` is its collected form,
   and the pass filters and tests the cap per page. `out` only grows and holds only rows that would be kept, so the
   same runs are refused. The message says "at least N rows". A client with only `score_interval` is read as one page.
   `connect` documents the gate as the way to stop a query between pages, pinned by a test.
2. **The name, a minor (the reporter's ask).** A public `iter_interval`. The reporter's own dry run no longer queries, so nothing
   waits on it today.

**Not changed:** a run **under** the cap still holds its kept rows, up to `max_rows`, because the table is sorted and committed
whole.

**Done when** repair 1's tests hold (they do: `test_a_run_over_the_cap_stops_at_the_page_that_passes_it` and the five beside
it), and repair 2 is sized.

## RM568 — a score that weights two alleles at one site gets no analytic mean and SD, since their counts depend on each other

**Severity** low · **Status** open — **a minor, parked until a consumer asks** (RM553's residual, filed by the lead
2026-12-15) · **Owner** compiler (`analytic_score_references.parquet`) · *related* RM542, RM553, D12, D14

An eligible additive score gets an analytic mean and SD worked out from its terms' allele frequencies, taking each
term's allele count as independent. Two counted alleles at one site break that: a genome holding two copies of one
holds none of the other. RM553 lets such a score be bound (PGS000007 to PGS000009 are real ones) and withholds its
analytic reference, saying how many sites caused it. Its terms are complete and its weighted sum can be computed; only
the reference distribution is missing.

**The repair.** The mean needs no change, being a sum of expectations. The variance gains a covariance term for each
pair of counted alleles at one site, `-2 * p1 * p2 * b1 * b2` added twice under Hardy-Weinberg, so the SD needs only the
frequencies and coefficients already stored. Where either frequency is missing the reference stays withheld.

**Parking condition:** a consumer that shows a multi-allelic Catalog score against a reference distribution. Anyone can
meet it today, since such scores already bind.

## RM574 — materializing a bound Catalog score has no size limit, and the frequency pass then asks gnomAD about every term

**Severity** low · **Status** open — **a minor, the even minor after 0.12**, decided (S214, just-dna-registry, filed by correspondence 2026-12-16; sized by the pm the same day) · **Owner** enricher (`catalog_terms.py`, `model_frequencies.py`, `enrich`'s and `enrich_frequencies`' signatures) · **Motivating case** S214 in CONSUMER_SUGGESTIONS_HISTORY.md · *related* RM542, RM551, RM552, RM566

`catalog_terms._read_file` keeps one `CatalogScoreTermRow` per line of the scoring file in a list, and nothing on the path reads
the record's `variants_number` or takes a limit. Genome-wide scores are ordinary in the Catalog: the reporter counted 93 of the
first 750 scores its API lists with over a million variants, PGS000333 with 6,606,785.

**Reproduced**, 2026-12-16, on made-up rows. Reading: 25,000 rows peak at 50 MB and 50,000 at 100 MB, so the cost is linear, about
2 KB a row (the reporter measured the same on 200,000), and 6.6 million rows come to about 13 GB. The frequency pass, with a
recording client: 1,000 Catalog terms, none placed, cost 150 requests and 3,000 lookups, because an unplaced term is asked by
its rsID and then with its two alleles in either order. At gnomAD's 10 requests a minute that is three times the reporter's
estimate: about 69 days for PGS000333.

**What a host can do today** (the reporter's, read and not run here): pass a `pgs_client` whose `download_scoring_file` raises
`PgsCatalogError` over a cap. The score is then `unverifiable` with that reason and no row is written. It bounds neither the
frequency pass nor a table that arrives already filled.

**Proposed:** a limit the host passes, in two places, because they are two costs.
1. **The terms pass:** a maximum number of terms per score, refused by name and never truncated (a part of a score is another
   score). Checked against the record before the download, and again while reading, since PGS000028 has more rows than its
   `variants_number` says. `expression.py`'s `max_rows` (RM566) is the precedent for the words.
2. **The frequency pass:** the same kind of limit on the term alleles it adds, or the terms left out of it unless asked for. A
   run over the limit says how many it did not ask about: nobody asked is not absent (`@unreachable-not-absent`).

**Open for the sizing:** whether there is a default limit (a run that works today would start to refuse) or only the parameter,
and whether RM551's cache lane changes the first number, since a local parquet costs the read and not the fetch.

**Sized (the pm, 2026-12-16): the even minor after 0.12, one seam with RM551 and RM552** (a bound Catalog score's input). Both
limits are parameters the host passes, with **no default limit**: a default would refuse runs that work today, and no published
module binds a score yet. If RM551's lane lands first, the first limit still counts terms rather than bytes, since memory grows
with the rows either way. Until then the reporter's client subclass is the workaround.

**Residuals** none yet.

## RM577 — a `resolution.csv` row whose key is spelled `RS…` places nothing, and reverse drops it

**Severity** medium · **Status** open — **a patch, decided** (RM539's residuals, the lead, 2026-12-19; sized by the pm the same day) · **Owner** compiler (`compiler/subjects.py`, the resolution reader, `compiler/reverse.py`) · *related* RM539, RM543, RM545

Reproduced on `build/013-rm539` (2026-12-16) from `reference_examples/apoe_klvs_meta`: with the resolution row's `variant_key` written
`RS10455872` for the variant `rs10455872`, validate says "rs10455872: not in the resolution table, position remains unset" and the
weights row compiles with no position. D5 makes `rs1` and `RS1` one key, so the table's key is matched as spelled where it must be matched
canonically (`just_dna_format.keys`). Reverse then files no row for the miss, and RM539's `variant_without_study` counts the variant as
not comparable on the second lap (its strict expected failure `test_reverse_keeps_the_placement_used_to_name_a_variant[uppercase_key]`).

**Direction.** Canonicalize the table's keys where it is loaded, once, so every reader (fills, `_placement_rows`, the orphan and study
checks, reverse) sees one spelling; the authored cell stays verbatim for reverse. Tests: an `RS…` key places the row, reverse writes it back,
and RM539's expected failure passes (remove its `xfail`).

**Sized (the pm, 2026-12-19): a patch on `main`, as directed.** A module carrying such a key gains a position it should have had, so
its derived cells move: that is a corrected derivation (Principle 3), declared in the patch's derivation record, never silent. It
rides the first patch after 0.12 if it is green when that patch is cut, and never holds it.

**Built (2026-12-20, on the `main` branch).** The compiler normalizes the active table's keys after overrides.
The SNP and positional fills, checks and `resolution_signature` use the same canonical keys.
Reverse normalizes the derived `variant_key` cell with `key_variant`, so placements and RM507's
unpositioned misses both come back under the canonical key. Recompilation repeats the warnings
and the next lap reproduces the same bytes.

**Residuals** none.

## RM578 — a placement filed only under a study's rsID reaches RM539's join but not the orphan check, the weights' `effect_unit` or reverse

**Severity** medium · **Status** open — **a patch, decided** (RM539's residuals, the lead, 2026-12-19; sized by the pm the same day) · **Owner** compiler (`table_checks._cross_validate_studies`, `parquets` weights study join, `reverse`) · *related* RM539, RM332

Reproduced on `build/013-rm539` (2026-12-16) from `reference_examples/apoe_klvs_meta`: the variant authored by coordinate
(`6:160589086 A>G`), the study by its rsID `rs10455872` with `effect_unit=SD`, and `resolution.csv` placing `rs10455872` at that coordinate.
RM539's check reads the two as one variant. Three other readers do not: validate warns "Studies reference variants not in variants.csv:
['rs10455872']" and "resolution.csv places 1 identity(ies) no table in this module names", the weights row compiles with `effect_unit`
null where the same module authored by rsID gets `SD` (a wrong derived value, so P3's correction record applies), and reverse drops the
row (RM539's strict expected failure `test_reverse_keeps_the_placement_used_to_name_a_variant[study_only]`).

**Direction.** One join for "a study names this variant", the one RM539 uses, read by the orphan check, the weights join and reverse's
choice of rows to keep (`@roster-is-as-wide-as-the-tables-it-reads`). Tests: the case above in both directions, the `effect_unit` equal to
the rsID-authored module's, the orphan warning gone, RM539's expected failure passing.

**Sized (the pm, 2026-12-19): a patch on `main`, as directed.** The `effect_unit` that was null is a wrong derived value, so this is a
corrected derivation (Principle 3): the patch's derivation record declares it, and names the cell that moves. Rides the first patch
after 0.12 if green at its cut, never holding it.

**Built (2026-12-20, on the `main` branch).** RM539's study join now supplies both orphan checks and
the study facts on weights. A study lead placed at a variant's coordinate supplies `effect_unit`
without either false orphan warning. Reverse still drops a placement filed only under the lead's
rsID because the artifact has no field for it. The `study_only` case remains a strict expected
failure. The enricher's subject collection is unchanged.

**Residuals** RM604 (reverse keeps a study lead's placement: a carrier column on `studies.parquet`, 0.13), RM602 (the
enricher may drop such a placement when it rewrites `resolution.csv`).

**The reverse half, sized (the pm, 2026-12-20): split out, a minor, 0.13, carried as `proxy_loci` already is.** The lead
found it has no carrier in the artifact, and refused the builder's private parquet footer metadata (invisible to a
sweep, dropped by any parquet rewrite). Of the lead's three options, (a) a locus column on `studies.parquet` is the one
the charter leaves: Principle 7 says a value that cannot survive the round trip means the artifact is missing a field,
which rules out (c), leaving it dropped. And the precedent is exact: `studies.parquet.proxy_loci` (RM331) already
carries a study's LD-proxy placement in `RESOLUTION_LOCUS_DTYPE`, and reverse already reads it as a carrier. (b), a
manifest field, would put a per-row fact in the manifest beside a parquet that carries the same kind of fact per row,
and add a field to `extra="forbid"` models for nothing the column cannot hold. So: one more carrier column beside
`proxy_loci`, the same struct, filled from the injected table for the study's own variant cell when that cell is
a key the variant tables do not carry, and read by reverse's carrier list. A new optional parquet column is
minor-legal (P3) and priced near free (P9); every module with a `studies.parquet` recompiles to a new
`artifact.digest` if the column is written on every one, which INTEGRATION_0_13 says. The patch lands the shared join;
RM539's `study_only` case stays a strict expected failure until the new item ships. The lead files it as its own
`RMn`, into 0.13's row.

## RM579 — beside the error for `resolution.csv` in two places, the compile also says no `resolution.csv` was injected

**Severity** low · **Status** open — **a patch, decided** (RM539's residuals, the lead, 2026-12-19; sized by the pm the same day) · **Owner** compiler (`compiler/resolution_step.py`) · *related* RM539

Reproduced on `build/013-rm539` (2026-12-16): with `resolution.csv` both at the root and under `derived/`, validate errors "… are the same
table in two places, and both are present" and also warns "No resolution.csv and no ensembl_cache injected; variants lacking a genomic
position are left unresolved. Produce a resolution.csv with just-dna-enricher." Two copies were found, so the warning is false and its
remedy wrong. **Direction.** Withhold `resolution_not_injected` when the read refused on a collision; test both messages.

**Sized (the pm, 2026-12-19): a patch on `main`, as directed.** The compile already refuses; only a false warning beside the refusal
goes. Any patch after 0.12 may take it.

**Built (2026-12-20, on the `main` branch).** The reader marks a collision unread, so both commands keep
the collision error and withhold `resolution_not_injected`. A missing table still warns when a
variant needs a position. The refusal and the choice of legal file locations are unchanged.
The separate warning for a header-only file remains with RM590.

**Residuals** none.

## RM583 — a cache lane names its declared-use gate (`terms`) but not its licence, so a host serving the lane cannot state one

**Severity** medium · **Status** open — **a minor, the even minor after 0.12**, decided (S219, just-dna-registry's correspondence seat, 2026-12-19; sized by the pm 2026-12-20) · **Owner** enricher (`caches.CacheLane`, `caches.LaneStatus`, the snapshot builders, `docs/CACHE_SURFACE.md`) · *related* RM178 (the four published snapshots with no `LICENSE.txt`), RM437 (`snapshot_group_terms`), RM163 (`@a-hosts-terms-are-not-its-contents-terms`)

**The gap, reproduced.** On `main` (0.12.0's code), 2026-12-19: twelve lanes of `CACHE_LANES` have `terms=None`
(`ensembl`, `ensembl_rsid_index`, `clinvar`, `constraint`, `civic`, `strchive`, `mitomap`, `mitomap_miss`, `mane`, `acmg`,
`opentargets`, `clinvar_gkm`). That is correct for what the field is: the code reads `lane.terms` only to call
`check_declared_use` (`caches.py` 1976 and 2081, `cli/cache_commands.py` 359 and 840), and the `mitomap` and `clinvar_gkm`
lanes' comments say why a licence that refuses no declaration leaves it `None`. But a host serving a lane (the registry's
`GET /lanes/{lane}` and `POST /lanes/{lane}/{table}`) has nothing else to read: no lane field names the licence, so a
MITOMAP row served through it cannot say "CC BY 3.0, attribution required" (`MITOMAP_TERMS`) apart from "none stated".

**The two joins that exist, measured from the registries, and why neither answers it.**

- `DerivedProducer.release_lanes` pairs a source with six of the twelve (`clinvar`, `clinvar_gkm`, `constraint`, `ensembl`,
  `opentargets`, `strchive`), computed over `DERIVED_PRODUCERS`. It says which licence row a **pass** writes, and is silent
  on a lane no pass reads: `acmg`, `civic` (kept out on purpose, `LANES_READ_WITHOUT_A_LICENCE_ROW`), `ensembl_rsid_index`,
  `mane`, `mitomap`, `mitomap_miss`.
- `SnapshotRelease.license` is written by four builders of the twelve (`civic_build`, `clinvar_gkm_build`,
  `opentargets_build`, `strchive_build`; `ipd_imgt_hla_build` too, a lane with `terms`). `LaneStatus` carries `release` and
  `release_unreadable` and no licence, so even a filled `release.json` does not reach a host through the status a lane
  reports.

**Our own half.** `CacheLane.terms` is the one field of the class with no `#:` comment; "the gate, not the licence" lives in
two lane comments only, which is where the registry read it. `docs/CACHE_SURFACE.md`'s field table now says `None` is no
statement about terms (the triage pass of S219); the source comment is package code, so it lands with this item.

**Candidates, each with where it falls short.**

1. **A `CacheLane` field naming the licence** (the reporter's ask): the `TERMS_BY_SOURCE` key(s) or the `SourceTerms`, and
   a reason stated iff there is none, with the biconditional guard `unpublished` and `unbuilt` use; checked against
   `release_lanes` wherever both name one. Additive on a dataclass a consumer reads, so a minor. Short: it is a hand-kept
   declaration beside the bytes, so a source that changes its licence changes it in a release nobody re-reads here; and it
   needs three shapes the reporter lists: several licences (`mitomap_miss`'s two parents, `ensembl_rsid_index` inheriting
   `ensembl`), per group (`ensembl`'s groups carry their own licensors, RM437), and a notice with no licence (`mane`,
   `MANE_TERMS.license` is `None`; `acmg`, which has no constant at all and whose lane says nothing grants redistribution).
2. **Every builder fills `SnapshotRelease.license`, and `LaneStatus` carries it** (the reporter's alternative). It adds no
   lane field and reads the terms from the bytes. Short: it takes effect only after each lane is rebuilt and republished;
   `LaneStatus` grows a field (a minor either way); and it answers nothing for a derived lane or a lane a host serves live,
   which the field in (1) still has to.

The two are not exclusive: (2) may be the evidence (1)'s guard checks against. The gate stays `terms`, unchanged, in both.

**What the reporter does meanwhile.** The registry describes `terms` as the gate (its 0.38.6) and states a CC BY lane's
attribution duty in prose; when a field ships it serves it as `licence` beside `terms` on both lane routes.

**Sized (the pm, 2026-12-20): candidate 1, in the even minor after 0.12** (a new public field is a feature).
- **The field names sources, never terms.** `CacheLane` gains a tuple of `TERMS_BY_SOURCE` keys (empty allowed), and a reason
  stated iff it is empty, with the biconditional guard `unpublished` and `unbuilt` use. A host reads the terms through the
  key, so a licence change is one edit to the constant, not one per lane. That one shape covers the reporter's three: several
  licences are several keys (`mitomap_miss`'s two parents, `ensembl_rsid_index` naming `ensembl`'s); a notice with no licence
  is a key whose `SourceTerms.license` is `None` (`mane`); per group stays RM437's `snapshot_group_terms`, which refines the
  lane's keys and is not restated. `acmg`, with no constant, gets one or the reason.
- **The guard checks against the evidence that exists.** A test over every lane, offline, set equality against
  `release_lanes` wherever both name a source (a registry computed in code, no bytes read). The four builders that write
  `SnapshotRelease.license` assert, in their own fixture tests, that it names the lane's sources; no test reads a real
  `release.json` (the cache and hub fences). Checked 2026-12-20: `MANE_TERMS`, `ENSEMBL_TERMS`, `GNOMAD_TERMS` (the
  `constraint` lane), `MITOMAP_TERMS` and `CLINVAR_TERMS` are all `TERMS_BY_SOURCE` members; ACMG has no constant.
- **Candidate 2 is not built.** Filling `SnapshotRelease.license` in every builder and growing `LaneStatus` waits on a
  rebuild of each lane and still answers nothing for a derived or a live lane, which the field does. A builder that already
  writes the licence keeps writing it, as the guard's evidence.
- `CacheLane.terms` gets its `#:` comment (the gate, not the licence) in the same build.

## RM585 — the ClinVar draft's "kept unjudged" warning says the links were drafted, counted before the cap and the PMID check drop some

**Severity** low · **Status** open — **a patch, decided** (the lead, 2026-12-19, a residual of RM575's build; sized by the pm 2026-12-20) · **Owner** enricher · *related* RM575, RM495

`draft --gene` from ClinVar warns `N citation link(s) kept unjudged: the citations table gives them no assertion-method role,
so they were ranked and drafted as before RM495.` N is counted in `_study_rows` at the role filter, before
`--max-citations` and the nine-digit PMID check. A link the cap or the PMID check then drops is still in N, so the sentence
says it was drafted when no `studies.csv` row came of it. RM575's `ClinVarDraftResult.unjudged_links` states the same
count and documents it as "kept at the role filter, before ranking and PMID validation", so the field is honest and the
sentence is not.

The repair is the sentence's, not the count's: either say "kept at the role filter" (the count unchanged, matching the
field), or count the links that wrote a row and say that. The warning's text is an API (`@warning-text-is-api`), so the
phrase a consumer greps stays, and `emitted_texts.py` moves with it.

**Sized (the pm, 2026-12-20): a patch on `main`, the first repair.** The sentence says the links were kept at the role filter,
before ranking and the PMID check, as `unjudged_links` documents; the count is unchanged. A second count of the links that
wrote a row is declined: one number, stated where it was taken, is enough, and the field and the sentence then agree. The
greppable phrase `kept unjudged` stays.

**Built (2026-12-20, on the `main` branch).** The “kept unjudged” warning now puts the count
at the role filter, before ranking and the PMID check. It still reports `unjudged_links`. There is
no second count of rows written.

**Residuals** none

## RM587 — formalize Hart et al. 2013's eight-SNP rule-based predictor as a module, in place of the HIrisPlex-S skin model

**Severity** low · **Status** open — **a minor, the even minor after 0.12**, decided (the person, 2026-12-19, D21; sized by the pm 2026-12-20) · **Owner** pm (scope), then
whoever authors the module · **Motivating case** the person, 2026-12-19: "2013 Hart, Croat Med J 8-plex — last model update. This is
the only open model, rules based. Formalize that instead." · *related* RM567 (superseded by this), RM542 (the `hirisplex` example), D17,
D18, D21

**The source.** Hart KL et al., *Improved eye- and skin-color prediction based on 8 SNPs*, Croat Med J 2013;54:248-256 (PMID 23771755,
PMC3694299, doi:10.3325/cmj.2013.54.248), open access; its licence is **not a clean CC BY** (the trial below). It is a decision tree over eight rsIDs, not a regression: no
coefficients exist to be missing, which is why it can be authored where the HIrisPlex-S skin model (RM567) could not.

**The question to size first.** Whether today's tables express a rule-based predictor (a tree of genotype conditions ending in a
class), or it needs a shape `model_terms.csv` does not have. If it does not fit, that is a schema gap to widen additively, and the
first step is a probe that tries to author it with the tables as they are and records what they lack (`@dogfood-lacks-are-results`).

**Sized (the pm, 2026-12-20): the even minor after 0.12, the pm's probe first (a trial, unattended).** The probe authors Hart's
eight-SNP tree from the paper (CC BY) with the tables as they are and records what they lack. A tree of genotype conditions over
several loci is not obviously a `model_terms.csv` shape (that table holds additive terms), so a gap is the likely result; its
shape is decided from the probe, against the rule that a new table kind costs about ten authored columns. Until the probe, no
shape is proposed.

**Trial (the pm, 2026-12-20): [probes/RM587_HART_2013.md](probes/RM587_HART_2013.md).** Hart's rules already fit `meta.csv`:
27 AND-combinations over 17 `variants.csv` rows validate, compile under `--strict` and round-trip to the same digests.
What the tables lack is **order**. Step 2 applies only when step 1 named no colour, and skin's "light" outranks its
"not dark". The trial approximated that order by listing complements, which assumes biallelic sites (two of the eight
are tri-allelic) and compiled without a warning. Also missing: a model handle on unscored rows, an outcome for "nothing
fired", a no-call rule, and k-of-n (10 rows today). The licence: the article prints "All rights reserved" and
"non-commercial use" beside a CC BY 2.5 link. Commercial use is unknown, not granted (`@no-named-licence`), and is a
point for a lawyer. Shape: A (widen `meta.csv` with a handle, a rank and a fall-through outcome), B (a rules table,
about 7 authored columns) or C (a bounded count in the member grammar). **For the even minor's interview, the pm's
default A.** **Decided: A, plus a `min_count` column (the person, 2026-12-22, D26, desk #910); the build is [PROPOSAL_0_14](proposals/PROPOSAL_0_14.md).** Specs and outputs on the overlay `pm/surveys` `rm587/` (9a57149).

## RM590 — the `resolution_not_injected` warning says "No resolution.csv" for a header-only table too

**Severity** low · **Status** open — **a patch, decided, the next on `main`** (the lead, 2026-12-20, RM584's residual; sized by the pm 2026-12-20: the code `resolution_not_injected` stays and the missing-file wording stays word for word, so a consumer matching either still matches; the header-only case gets its own sentence. No consumer's code quotes the text, only just-module-creator's `previous_issues.md` as a record) · **Owner** compiler · *related* RM584

**What was seen.** RM584's build (0.13) made the strict unplaced refusal tell a missing `resolution.csv` from one read
with no rows (`InjectedResolution.present`, not truthiness). The separate warning `resolution_not_injected`
(`just_dna_compiler.resolution_findings`) was outside that item and still words both as "No resolution.csv", so an
author whose enrich wrote a header-only table is told to supply a file that is there. Reproduced by RM584's builder.

**Direction.** Key the warning on file presence as RM584 did, with two wordings: no file, and a file read with no rows
(the last enrich placed nothing; run `just-dna-enricher enrich --strict` for its reason). The warning code stays; a
test pins both wordings and asserts they differ.

**Built (2026-12-20, on the `main` branch).** Both commands pass `InjectedResolution.present` to
`resolve_variants`. A header-only table now gets its own warning under `resolution_not_injected`,
with `just-dna-enricher enrich --strict` for the reason. Tests pin both messages in both modes,
including the original missing-file text verbatim. The warning also covers an overlay that
suppresses every placement without claiming the file itself is empty. A collision still
withholds the warning. Placement and strict refusal rules are unchanged.

**Residuals** none.

## RM591 — the CIViC refutation check's info log says "no snapshot provisioned this run" after a failed inspection

**Severity** low · **Status** open — **a patch, decided, the next on `main`** (the lead, 2026-12-20, RM589's residual; proposed as a minor because the fold lived only on `0.13`, sized a patch by the pm 2026-12-20: RM509 shipped in the 0.12.0 re-cut, so the fold is in a published release, and the line is an info log, not a warning a consumer greps. The builder reproduces it first) · **Owner** enricher · *related* RM589, RM509

**What was seen.** RM589's build (0.13) made the CIViC `published_refutation` skip's detail carry the failed path and the
operating system's reason when inspection of the CIViC lane fails (RM509's `LaneInspectionError`). The check's own
info log in `just_dna_enricher.civic_refutation` (`CIViC refutation check skipped: no snapshot provisioned this run.`)
was outside that build's file list and still fires on the reference being `None`, so a run whose lane was there and
unreadable logs both the warning naming the path and a line saying nothing was provisioned. Reported by RM589's
builder; not yet reproduced by the lead.

**Direction.** The log speaks only for the not-there state: the caller passes the inspection error as a named argument,
or the check is not entered when inspection failed (the warning already said it). Check the ClinVar twin in
`clinical.py` (`ClinVar clin_sig cross-check skipped: no snapshot provisioned this run.`) for the same fold and fix it
in the same shape if it reaches that state. A test over an unreadable lane (`test_unreadable_lane.py`'s fixtures)
asserts the not-provisioned line is absent there and still present when nothing is provisioned.

**Built (2026-12-20, on the `main` branch).** Reproduced the two conflicting lines. After a failed
inspection `enrich` now leaves the CIViC refutation check uncalled. The warning still gives the path
and reason, and a missing snapshot still gets the info line. Both ClinVar callers already distinguish
these cases, so the twin needed no change. The test exercises both lanes in both states.

**Residuals** none

## RM592 — the reference-allele record leaves a resolved row with no `ref` out of every count, so "compared" and "could not compare" read the same

**Severity** medium · **Status** open — **a patch, decided; the typed counter in the even minor after 0.12** (S221, just-module-creator's liaison, 2026-12-20; sized by the pm 2026-12-20) · **Owner** enricher (`sequences.verify_reference_alleles`, `enrich/verification_records.py`) · *related* RM593, RM594, RM595 (the same report, by tier), RM340, `@vrs-coverage`, `@tautology-zero`

**The defect.** `sequences.verify_reference_alleles` (`sequences.py` 945) skips any row with no `chrom`, `start` or `ref`, and
the `reference_allele` record it feeds counts only the rows it compared. The record already names one population outside
its denominator, the rows whose reference read failed (`verification_records.py` 184); a resolved row that carries no `ref`
is in no count and no sentence. The reporter's CYP2C9 module: 131 resolved rows, `reference_allele` `subjects: 121,
findings: 0, skipped: null`, and ten rows nothing mentions.

**Reproduced** on `main` d996bf70 (0.12.0's code; 0.11.0 is the newest on PyPI), 2026-12-20: `draft --gene CYP2C9 --offline`
from this machine's CPIC snapshot (built 2026-09-02), then `enrich --offline`, gives the reporter's ten rows exactly: four
`source=authored` with no rsID, six `source=cache` with an rsID. Run again with this machine's GRCh38 FASTA
(`--sequence-uri fasta+file://…`), the record reads `subjects: 79, findings: 0, detail: null` over 89 rows: the ten are in
no count. With `*1`'s allele copied into `ref` at every site, it reads `subjects: 89, findings: 0`.

**The split S127 asked for does not sort these ten.** All ten are coordinate-only rows the CPIC drafter wrote with a position
and a defining allele and no `ref`. The six with an rsID got it from the position back-fill (`resolver.py` 322: "Fill the
rsid; the frozen variant_key stays the coordinate"), which takes the rsID only. This machine's Ensembl lane
(ensembl-variation 2026_07_13, read 2026-12-20) holds a REF at all six positions (rs2031306438 T, rs2493007059 TTGG,
rs1589405327 G, rs2492591664 A, rs2032054912 A, rs147665916 G), and the base is not taken even where the defining
allele is one of the lane's ALTs (`*80` set to the lane's `C` at 94938719: rsID back-filled, `ref` empty). So a newer lane
cures none of them: the reason is one,
"this row states no reference base", and that is what the record should say. Where the base could come from is RM595.

**The repair.** The `reference_allele` record's `detail` says how many resolved rows carry no reference base and were not
compared, and names them by variant key, beside the existing unread sentence. A
run where every row lacks a base must not read as `findings: 0` over a clean comparison (`@tautology-zero`): the sentence
says nothing was compared. Message text only, under `@warning-text-is-api`, the existing phrases kept: a patch, as RM340 was.

**A typed counter is a minor.** A field on the `reference_allele` record (a count, `None` when the check did not run) is a
new field on an `extra="forbid"` model, so an old reader refuses the record: a minor with its row in that release's
INTEGRATION § 1. The `detail` sentence does not wait for it.

**Not taken, and not reopened.** RM340's refusals stand: no new `status` member, no second `source` value. A count in the
attestation is a different repair from either.

**Tests.** A module with one coordinate-only row and no `ref`, run through `verify_reference_alleles` with a local sequence:
the record names the row and the count; a module whose rows all lack `ref` says nothing was compared. Red on the old code.

**Sized (the pm, 2026-12-20).** The `detail` sentence: a patch on `main`, the next one, with RM595. The typed counter: the
even minor after 0.12, beside RM594, so the two new fields on `extra="forbid"` models share one INTEGRATION § 1 row set. It
is new reporting surface, not a repair: the sentence already repairs the silence.

**Built (2026-12-20, on the `main` branch).** The `reference_allele` detail counts resolved
rows without a reference base and gives examples by variant key alongside any failed reads.
Symbolic claims stay outside that count. With no stated base to compare the record says
`nothing_to_check`, so a reader cannot mistake it for a clean run. Only the internal `RefCheck`
carries the keys and count. The record schema is unchanged.

**Residuals** RM592's own second half, the typed counter on the `reference_allele` record, stays open in this entry
for the even minor after 0.12.

## RM593 — a `haplotypes.csv` site that compiles with a null `ref` is named nowhere, though every haplotype not listing it loses the base S118's rule reads

**Severity** medium · **Status** open — **a minor, 0.13, decided** (S221, just-module-creator's liaison, 2026-12-20; a new warning code; sized by the pm 2026-12-20) · **Owner** compiler (`resolution.resolve_positional_rows`, the haplotype checks in `compiler/table_checks.py`) · *related* RM592, RM594, RM595 (the same report, by tier), RM375, `@the-signal-may-already-be-firing-with-the-wrong-words`, `@ploidy-behind-resolution`, `@no-rerun-with-counts`, `@warning-code-names-the-finding`

**The rule it costs.** TABLES.md § `haplotypes.csv` (S118): a haplotype carries the reference at every site of its gene it
does not list. Where the compiled row's `ref` is null, a reader taking the base from the artifact has nothing to give, so
every haplotype not listing that site cannot be placed. A caller reading REF from a VCF has its own base. (The compiler's
own phase-ambiguity check reads only an authored `ref`, so it is blind on a CPIC draft whether or not a site is null:
RM596, found on the same probes. A first version of this paragraph blamed the null sites for it; filling only the twelve
does not bring the warning back.) The silence is wrong for everyone: the artifact carries `ref` on most sites and null on some, and nothing says which.

**Reproduced** on `main` d996bf70 (0.12.0's code), 2026-12-20, offline: `draft --gene CYP2C9` from this machine's CPIC
snapshot, `enrich --offline`, `compile --strict`. Green. `haplotypes.parquet` has 88 CYP2C9 sites, **12 with a null `ref`**,
the reporter's twelve; by the reporter's stat 1 of 2,850 distinct pairs is placeable (`*1/*1`, CPIC's reference row, which
lists every site). The twelve end null three ways, and each needs its own sentence:

1. **Ten: the resolution row has no base** (RM592's rows). The VRS coverage line fires (`10 allele(s): no ALT recorded`)
   but names no site, no haplotype and not `ref`: the signal is already firing with the wrong words.
2. **rs9332131: several loci, both coordinate cells authored, and nothing said.** `resolve_positional_rows` (`resolution.py`
   497) leaves a row whose rsID meets more than one hosting locus. It counts it (`unplaced_ambiguous`, the existing
   *"have no chrom+start … at more than one locus"* sentence) only when the row lacks `chrom` or `start`; a row authoring both
   takes a bare `continue`, with no count and `ref` left null. In the CYP2C9 run, enrich keeps both loci of rs9332131
   (94949281 `G>GA` and `GA>G`, hosting undecided) and the compile says nothing of it. Isolated on the reference example
   `cyp2c19_star_alleles`: `chrom` authored on every `haplotypes.csv` row and a second locus for rs12769205 five bases on,
   strict green, the three rows at 94775367 compile with a null `ref`, and no line names them (6 of 595 pairs placeable).
3. **rs1304490498: the enricher recorded the spelling `undecided`.** The existing sentence fires (*"left exactly as
   authored"*) and names the row; it does not say that the site's base is now missing for every other haplotype.

**The repair.** One finding over `haplotypes.csv` after the positional fill (its input exists only then,
`@ploidy-behind-resolution`): per gene, the sites with a null `ref` that some haplotype of that gene does not list, and how
many haplotypes that leaves without a base there, grouped by the three reasons above, never one line per row. It embeds
counts, so it is emitted once and deduped where the pre-flight also runs (`@no-rerun-with-counts`). It warns in both modes,
as the VRS coverage line does (`@vrs-coverage`): the rows contradict nothing, and `strict` means reproducible. A gene where every haplotype
lists every null site is silent.

**Why a new code, and so a minor.** Case 2 cannot ride the existing unplaced sentence: it is the detail of a sentence whose phrase
*"have no chrom+start"* a consumer pins (`positional.UNJOINABLE_PHRASE`, just-dna-registry's facet), and these rows have both. Case 1's VRS
line is about identity, a different remediation (`@warning-code-names-the-finding`). A new warning code is a new closed
member, an old-reader break listed in that release's INTEGRATION § 1.

**Not this item.** RM375's respelled fill (`_SPELLING_FREE`, rsid and chrom only) also leaves `ref` null on purpose, and
correctly: the locus's base belongs to another spelling. It falls under the same finding when it strands a site; the
fill itself is not reopened.

**Tests.** Both probes above as fixtures: the finding names each null site and its count of unlisting haplotypes, grouped by
reason; the reference example unmodified stays silent. Red on the old code.

**Sized (the pm, 2026-12-20): 0.13, never holding the cut.** It repairs a silence (case 2 is a bare `continue`), which is an
odd minor's class, and its new code needs a minor. If it is unbuilt when 0.13's build round ends, it moves whole to the next
fix minor. RM595 makes it fire less on new CPIC drafts, not never: cases 2 and 3 and every module drafted before RM595 remain.

**Built (2026-12-22, on the `0.13` branch).** The positional fill records why it left a reference
empty, including a choice between several hosts when the author supplied both coordinates.
`validate` and `compile` warn once per gene and reason under `haplotype_site_without_ref` in both
modes. Each line counts the affected sites and shows up to three with their counts of distinct
haplotypes that omit them. A respelled event keeps its own explanation. No base is inferred,
the joinability warning stays as written and RM594's diplotype counts remain separate.

**Residuals** RM635 (withhold the count when validation rejected a haplotype row) and RM636 (an
unread resolution table told apart from a skipped fill, so a missing reference is also reported when
resolution is absent, disabled or skipped for another build), both filed 2026-12-22 at the landing.

## RM594 — the manifest does not say how many of a gene's diplotypes the artifact alone can place

**Severity** low · **Status** open — **a minor, the even minor after 0.12, decided** (S221, just-module-creator's liaison, 2026-12-20; a new manifest field; sized by the pm 2026-12-20) · **Owner** compiler (manifest stats) · *related* RM593 (the warning this counts beside), RM592, RM595, `@vrs-coverage`, `@dont-discard-computed`

**The ask.** The reporter's stronger form: per gene, the distinct diplotype pairs whose two haplotypes are both placeable
with the `ref` the artifact carries, under S118's rule (a haplotype carries the reference at every site of its gene it
does not list). Their 20-line reading over `haplotypes.parquet` and `diplotypes.parquet` is in S221. On `main` d996bf70,
the reporter's CYP2C9 case reproduced from this machine's CPIC snapshot gives 1 of 2,850; the reference example
`cyp2c19_star_alleles` gives 595 of 595, and 6 of 595 or 1 of 595 with one site stranded (RM593's probes).

**Why it is the compiler's.** The rule is the format's (TABLES.md § `haplotypes.csv`), so the count belongs beside it
rather than in each consumer's copy of the arithmetic (`@dont-discard-computed`). It reads only the compiled tables: no
reference, no network, a property of the module.

**Its shape.** Two counts per gene, never a ratio or a boolean, as `vrs_alleles` / `vrs_alleles_identified` are
(`@vrs-coverage`): the distinct pairs, and the pairs placeable from the artifact alone. Its words must say "from the
artifact alone": a caller reading REF from a VCF can place more.

**Legality.** A new optional manifest field: a minor, with its row in that release's INTEGRATION § 1 where the model it
lands on is `extra="forbid"`.

**Tests.** The CYP2C9 and CYP2C19 probes as fixtures, the expected counts computed in the test from the parquets, never
read off this entry; a module with no `diplotypes.csv` carries no field.

**Sized (the pm, 2026-12-20): the even minor after 0.12.** A new statistic is a feature, so the even minor takes it, with
RM592's typed counter. RM593's warning in 0.13 carries the signal meanwhile.

## RM595 — a CPIC-drafted haplotype site carries no `ref`, though CPIC states the base on its reference allele's row

**Severity** medium · **Status** open — **a patch, decided: candidate 3** (S221, just-module-creator's liaison, 2026-12-20; picked and sized by the pm 2026-12-20) · **Owner** enricher (`pgx_draft`) · *related* RM592, RM593, RM594 (the same report, by tier), `@hint-redundancy-bearing`, `@identity-whole-or-none`, `@draft-appends`, `@tautology-zero`

**The question, the reporter's.** For a coordinate-only single-base site the reference base is a fact of the assembly the
run already reads (seqrepo): is filling `ref` from it in scope? Their author does not want invented bases.

**What is there.** On `main` d996bf70, the CYP2C9 module drafted from this machine's CPIC snapshot carries no `ref` on any
`haplotypes.csv` row (the drafter writes `rsid`, `chrom`, `start`, `allele`). Ten sites get no base downstream either
(RM592). But the module already states each base once: CPIC's reference allele, drafted as `*1`, lists every site with
the reference nucleotide (`*1,,10,94938719,T`, where `*80` writes `G` and Ensembl's lane has `T>C`). The format does not
read it, and should not: here CPIC uses `*1` for CYP2C9's reference, and TABLES.md says the `*1` exemption infers
no definition.

**The candidates.**

1. **The enricher fills `resolution.csv`'s `ref` from the reference sequence.** Refused by `@hint-redundancy-bearing`,
   which names this pair: `verify_reference_alleles` would then compare the sequence with itself, and a row would move
   from honestly unchecked to apparently checked (`@tautology-zero`). The row's `variant_key` was minted without `ref`
   and is frozen, so the row would also carry a base its key does not. For a site with no ALT the event's length is
   unknown, as the reporter says.
2. **The position back-fill takes the lane's REF with the rsID** (six of the ten). The same tautology, since Ensembl's REF
   is the reference base, and the same frozen key; it reaches only rows the lane names.
3. **The CPIC drafter writes the base CPIC states on its reference allele's row into `haplotypes.csv` `ref`.** A source's
   statement, so `verify_reference_alleles` compares two independent things and a wrong one is caught. Drawbacks: it changes
   what a draft writes into an authored file, and drafting appends and never mutates (`@draft-appends`), so a module drafted
   before it keeps its null until its author re-drafts the rows; a new draft's coordinate-only key would gain the base
   (`chrom:start` to `chrom:start:ref`, by `derive_variant_key`'s order), so an old draft and a new one of one gene name the site differently; it reaches
   CPIC drafts only; and a multi-base reference (`DEL…` sites) needs the anchor the drafter already reads for spelling,
   withheld offline as today.
4. **Nothing is filled; RM592 to RM594 make the gap visible**, and the author fills `ref` by hand from CPIC. Drawback: every
   CPIC module repeats the hand step, and the reporter's ten-of-twelve shape stays the default output of a draft.

**Proposed: 3, with RM592 and RM593 whichever is taken.** It answers the reporter's "not invented" with the source's own
base rather than the assembly's, keeps the reference check a check, and gives the phase-ambiguity check authored bases
at every site (RM596). It adds, removes and retypes nothing in the schema
(`HaplotypeRow.ref` exists since 0.4.0), so a patch; the pm sizes it and picks among the four.

**Tests.** A drafted CYP2C9 `haplotypes.csv` carries `ref` at every site where CPIC's reference row states a single base,
equal to that row's allele; offline, a `DEL…` site is withheld as today; `verify_reference_alleles` over a drafted row whose
`ref` is altered reports the finding. Red on the old code.

**Sized (the pm, 2026-12-20): candidate 3, a patch on `main`, the next one, with RM592's sentence.** Candidates 1 and 2 are
refused by rules already in force (`@hint-redundancy-bearing`, `@tautology-zero`), so they are not options. Between 3 and 4,
3 has nothing against it that 4 avoids: a coordinate-only key gaining `:ref` happens only in a new draft, which an author
re-drafts on purpose and which moves `content_signature` anyway. Under 4, every CPIC draft keeps shipping the
ten-of-twelve shape. The CHANGELOG line says that a new draft's coordinate-only keys now carry the base. RM593 still covers
the modules drafted before this patch.

**Built (2026-12-20, on the `main` branch).** Candidate 3 uses the only allele that states a
value at every site in CPIC's definitions for the gene, before `--allele` filters the rows. This
selects `*38` for CYP2C19 and `B (reference)` for G6PD. If no allele qualifies or several do, the
drafter leaves `ref` empty for the gene and warns once with the reason. Otherwise it copies a
single unambiguous A, C, G or T to new single-base rows at that site, even offline. New
coordinate-only keys include the base. Appending leaves older rows and their keys alone.
Notation spelling, the resolver and the position back-fill are unchanged.

**Residuals** RM596 (the phase check's docstring, corrected in its build), RM603 (the `--allele` filter keeps `*1` by
name, which for CYP2C19 keeps a variant allele and drops the reference row `*38`).

## RM596 — the phase-ambiguity check reads only an authored `ref`, so on a CPIC draft it misses CYP2C9's `*1/*71` against `*10/*12`

**Severity** medium · **Status** open — **a patch, decided: candidate (1), the next patch on `main`** (found triaging S221, 2026-12-20; a check that should have fired, no schema change; sized by the pm 2026-12-20) · **Owner** compiler (`table_checks._cross_validate_phase_ambiguity`, its call in `validate.py` 442) · *related* RM593 (the same probes), RM595 (candidate 3 would also feed it), `@ploidy-behind-resolution`

**The defect.** The check treats a site a haplotype does not list as reference, and normalizes a listed allele equal to the
row's own `ref` to the same sentinel. It runs in `validate.py` over the authored rows, before the positional fill, so the
only `ref` it can see is an authored one. A CPIC draft authors none, and CPIC's reference allele (`*1`) lists every site
with its reference base: so `*1`'s explicit bases never equal "unmentioned", and a diplotype with `*1` never collides with
one that carries the same bases by omission. The docstring says that on a CPIC-drafted table the check "correctly finds
nothing, because sparse definitions genuinely do not collide"; CYP2C9 is a counter-example.

**Reproduced** on `main` d996bf70, 2026-12-20, offline, `draft --gene CYP2C9` from this machine's CPIC snapshot (built
2026-09-02): `*71` is exactly `*10` plus `*12` (G at 94949280, T at 94989020), so `*1/*71` and `*10/*12` are one unphased
genotype. As drafted, enriched and compiled `--strict`: no phase warning. With `ref` authored at the twelve sites S221
names only: still none, and every pair is placeable. With `ref` authored at all 88 sites (copied from `*1`'s alleles, which
the reference-allele check then compares against GRCh38: 89 rows, 0 findings): *"CYP2C9: 1 group(s) of diplotype rows are
indistinguishable without phase … e.g. *1/*71, *10/*12"*. Whether the two rows' conclusions really differ is the check's
own test, which it passed once it could see the bases.

**The repair, two candidates for the pm.** (1) Run the check where the filled `ref` exists, after the positional fill
(`@ploidy-behind-resolution`); the pre-flight then sees it only where `resolution.csv` is present, and a site whose `ref`
stays null (RM593) still hides a collision. (2) Treat the gene's reference haplotype's listed allele at a site as that
site's reference when no `ref` is known; drawback: "the reference haplotype" is CPIC's convention, and TABLES.md says the
`*1` exemption infers no definition, so the rule would need a stated source (CPIC's reference row) rather than a name.
Proposed: (1). A warning that now fires is a corrected derivation of `manifest.compilation.warnings` on every CPIC module
with such a pair, declared in the patch's derivation record; nothing authored moves.

**Tests.** The CYP2C9 draft as a fixture: the warning names `*1/*71` and `*10/*12` with no authored `ref`; the reference
example `cyp2c19_star_alleles` keeps whatever it reports today, asserted equal before and after. Red on the old code.

**Sized (the pm, 2026-12-20): candidate (1), a patch, the next on `main` beside RM592's sentence and RM595.** The warning
and its code (`diplotype_phase_ambiguous`) exist and are warn-only in both modes, so firing where it was blind adds no
closed member and refuses nothing a reader accepted: a corrected derivation of `manifest.compilation.warnings`, declared
as RM577 and RM578 were. Without `resolution.csv` the check sees what it sees today, so moving it loses nothing. Its
message embeds a count, so it runs once, after the fill, and the pre-flight's copy dedupes (`@no-rerun-with-counts`).
Candidate (2) is refused: it reads a convention off a name, which TABLES.md's `*1` exemption declines to do. RM595's
candidate 3 feeds it on new drafts; RM596 is what reaches modules drafted before RM595. A site RM593 leaves null still
hides a collision, and RM593's finding is what names that site.

**Built (2026-12-20, on the `main` branch).** Validation and compilation now count ambiguous pairs
after the positional fill. Both see an authored `ref` even when the fill is skipped, and the compile
keeps one copy of the warning. The CYP2C9 fixture reproduces the collision in both modes and keeps
the same warnings through reverse. CYP2C19 stays quiet. No definition is inferred from `*1`, and
a site left without a `ref` can still hide a collision (RM593). The patch cut will declare the
corrected derivation of `manifest.compilation.warnings`.

**Residuals** none

## RM597 — a full `--rederive` retires a licence row that only a kept `resolution.csv` row's `authority` names

**Severity** low · **Status** open — **a patch, decided, the next on `main`** (RM569's residual, item (2) of its build note; homed by the pm 2026-12-20 on the lead's ask) · **Owner** enricher (`enrich/orchestration.py`, the licence rows a full run writes and retires) · *related* RM569 (the kept rows this strands), RM572 (its item (1)), `@write-the-sourcerow`

**The defect, as RM569's build recorded it.** Since RM569 a plain `enrich` and a `--rederive` keep a `resolution.csv` row
for a variant no table names when its `authority` is `manual` (`_leftovers`): it joins the table at the write and is in
none of the run's checks, counts, ids or licence rows. A full `--rederive` retires its own licence rows that no committed
row names (`@write-the-sourcerow`, "a run that answered every row retires its own licence row no committed row names").
It reads the names off the rows it wrote, never off a kept one, so a source that only a kept row's `authority` names
loses its `sources.csv` row while the kept row still cites it.

**The repair.** The retirement asks the table as committed, kept rows included, never the run's own rows alone: a source a
kept row names keeps its licence row. Nothing else of RM569's decision moves (a kept row stays outside the run's checks
and counts). No authored surface changes; `sources.csv` keeps a row it lost before, which is the declared correction.

**Not decided here:** whether the kept row's `authority` should reach the compile's licence gate at all is RM569's closed
call; this item only stops the enricher contradicting the table it commits.

**Tests.** Reproduce first: a module with one `manual` row whose source no other row names, `enrich --rederive`
offline; the licence row survives and the table and `sources.csv` agree. Red on the old code.

**Built (2026-12-20, on the `main` branch).** A full `--rederive` now spares an existing resolution
licence when only a kept `source=manual` row names its source. The test covers both an authority and
a placement witness, retires an unused licence beside each and checks both files byte for byte on
the second offline run. The kept row creates no licence, supplies no release label and still enters
no check, count or id. The compile gate is unchanged.

**Residuals** none

## RM601 — a `haplotypes.csv` site authored by coordinate alone records no ALT, so its indel gets no VRS id and no spelling verdict, and a symbolic allele's anchor is checked by nothing

**Severity** medium · **Status** open — **a minor, 0.13, decided: candidate (1) and the symbolic finding** (S222, just-dna-curation, 2026-12-20; sized by the pm the same day) · **Owner** enricher (`enrich`'s authored-row branch, `vrs.VrsMinter`, `sequences.spelling_verdict`) · *related* RM251 (the rsID-plus-coordinate half of this, shipped in 0.7.1), RM270 (`left_aligned`, `vrs_id` on the PGx parquets), RM592, RM595 (a CPIC site with no `ref`), `@resolution-reads-pgx-tables`, `@symbolic-alleles`

**The defect.** A `haplotypes.csv` row that names its site by `chrom` + `start` + `ref` and no rsID takes `enrich`'s
authored branch: its `resolution.csv` row is the authored cells, `source=authored`, with `alts` empty. PGx tables key
without `alts` by design (`@resolution-reads-pgx-tables`), so the haplotype's own `allele` never reaches the row. With no
ALT recorded, `VrsMinter` mints nothing, `spelling_verdict` judges nothing, and `haplotypes.parquet` carries `vrs_id`
null. COMPILER.md's VRS section says "both spellings of one event carry one id" and lists `haplotypes` among the
VRS-bearing parquets. For this shape there is no id, so a caller's other spelling of an indel in a repeat meets the
haplotype row nowhere. RM251 closed the same hole for a row that also carries an rsID the snapshot knows. A
coordinate-only row was not part of it.

**Symbolic alleles have a second, independent gap.** `<DEL:n>` takes VCF 4.4 §1.6.1 item 4's anchor: POS is the base
before the event, and the padding base is required. A row anchored one base along passes everything. The
reference-allele check compares one base, which matches the reference at either position
(`@a-one-base-allele-hides-an-off-by-one`), and the key and compile do not object. A `<DEL:n>` at a precise position is
also always spellable, because the deleted bases are the reference's. SCHEMAS.md already says the spelled form is the
default when the sequence is known, but nothing tells an author who wrote the symbolic one.

**Reproduced** on `main` aea7f64b, 2026-12-20, offline, against this machine's GRCh38 FASTA. S222's deletion is CYP2C9's
10 bp `g.94942213_94942222del` (CPIC's spelling), which sits in a repeat. The four one-row modules were: CPIC's spelling
anchored (`10:94942212 AAGAAATGGAA>A`); the left-aligned one (`10:94942205 CAATGGAAAGA>C`, which
`sequences.left_normalize` returns for it, and which Ensembl's cache places as rs1304490498); `<DEL:10>` at 94942212;
and `<DEL:10>` one base along at 94942213. `enrich --offline --sequence-uri fasta+file://…` and `compile` ran clean on
all four. Each `resolution.csv` row has `alts` empty and no `left_aligned`, and each `haplotypes.parquet` row has `alts`
and `vrs_id` null. The only signal is the coverage line, `1 allele(s): no ALT recorded, and a VRS allele id names
exactly one allele`. The reference-allele check compared the one-base-off row and found nothing. Called directly,
`VrsMinter.mint` gives both spelled forms one id, `ga4gh:VA.CERo7dFoxMB9IZ8Ig2DEX-YShJr1APAg`, so the id exists and is
simply never asked for on this path. The three `<DEL:10>` anchors get three different `variant_key`s and no id.

**Candidates, for the pm.**

1. **Record the site's authored alleles as the row's ALTs.** The ALTs would be every haplotype `allele` at that
   `(chrom, start, ref)` that is not `ref`, sorted. That mints an id per ALT, judges `left_aligned`, and lets
   `haplotypes.parquet` copy the id by allele as it does for an rsID row. Drawback: `alts` on `resolution.csv` is a fact
   column, and filling it from the module's own claim makes the compiler's cross-check compare the module with itself,
   the photocopy RM251 removed. So the row would need a source that says so (it stays `authored`), and a reverse that
   does not write the ALTs back into an authored table, which has no such column.
2. **Mint without recording `alts`.** Write `vrs_id` (and `left_aligned`) for each authored allele beside an empty
   `alts`. Drawback: `vrs_id` is parallel to `alts` by contract (`@vrsid-per-alt`), so this breaks that rule for one
   table or needs a second column. The second column is full cost on the authored side of the seam if it ever reaches
   reverse.
3. **Document it and do nothing in code.** COMPILER.md's VRS section and TABLES.md's `haplotypes.csv` say a
   coordinate-only site carries no id, so the author writes the spelling the consumer's calls carry. Drawback: the join
   the VRS id exists for is unavailable on exactly the PGx sites where indels in repeats are common.

The symbolic half is separable: a finding from `enrich` on a `<DEL:n>` at a precise position, saying the reference
spells it and naming the spelled form, which needs a new warning code (a minor). Proposed: (1) for the first half, since
it is the only one that gives the parquet what its documentation already promises. The symbolic finding goes beside it.
Either changes what `resolution.csv` records for an existing module (`needs_rederive` for `resolution.csv`), declared in
the release's derivation record. Nothing authored moves.

**Tests.** The four S222 modules as fixtures: today, `vrs_id` null on all four (red after the repair for the two spelled
ones, which share one id); the `<DEL:10>` rows keep no id. A module with an rsID keeps what RM251 gives it, asserted
equal before and after.

**Sized (the pm, 2026-12-20): a minor, 0.13, candidate (1) with the symbolic finding beside it.** 0.13 is a fix minor,
and this is a fix: COMPILER.md promises a VRS id on `haplotypes.parquet` that this path never asks for. It is a minor,
not a patch, because the symbolic half adds a warning code, and RM593 already sits in 0.13 on the same ground.
Candidate (2) breaks `@vrsid-per-alt` or adds a second column for one table. Candidate (3) leaves the promise broken on
the sites where indels in repeats are common. So neither of them is a fork for the person. Candidate (1)'s drawback is
settled by rules already standing, and the build keeps them:

- **ALTs drawn from the module are not evidence about the module.** Every check that compares a haplotype's alleles with
  the ALTs of the row it resolves to (the allele-membership union, `@membership-union`) withholds on a row whose ALTs
  came from the authored branch. It counts that row as not compared, never as agreeing (`@tautology-zero`). A test
  asserts the withhold.
- **The row stays `source=authored`**, and reverse writes those ALTs only to `resolution.csv`, never into
  `haplotypes.csv`, which has no such column. The round trip (P7) is asserted on the four fixtures.
- **A corrected derivation, declared (P3):** `resolution.csv` needs a re-derive on any module with a coordinate-only
  site, and `haplotypes.parquet`'s `vrs_id` moves from null. The release's derivation record names both. Nothing
  authored moves, so `content_signature` stays.

**Built (2026-12-22, on the `0.13` branch).** The authored resolution row now takes the sorted
non-reference alleles at a coordinate-only haplotype site with `ref`. The existing spelling,
minting and parquet paths carry the result. The membership union withholds on the module's own
alleles. Reverse keeps them in `resolution.csv` alone. A precise `<DEL:n>` gets one aggregated
`symbolic_deletion_spellable` warning when the sequence spells it. It gets no ID or automatic
repair. The rsID pair path stays as in RM251. All four S222 modules round-trip with the same
authored content and a stable artifact digest on recompile.

**Residuals** RM637 (a manual coordinate-only placement read as copied ALTs after reverse).

## RM602 — `enrich` may drop a `resolution.csv` placement that only a study's lead rsID uses when it rewrites the table

**Severity** low · **Status** open — **a patch, proposed** (the lead, 2026-12-20, RM578's residual) · **Owner** enricher (the subject collection `enrich` rewrites `resolution.csv` from) · *related* RM578, RM539, `@roster-is-as-wide-as-the-tables-it-reads`

**What was seen.** RM578's build (on `main`, for the first patch after 0.12.0) made the compiler read one join for "a study
names this variant": a variant authored by coordinate and a study naming it by rsID are one subject once `resolution.csv`
places the rsID there. Its builder reported that the enricher's own subject collection, the one `enrich` rewrites
`resolution.csv` from, does not read that join, so a machine-written placement used only by a study's lead rsID can be
discarded on the next `enrich`. **Unchecked:** the lead has not reproduced it.

**Direction.** Reproduce first (`reference_examples/apoe_klvs_meta` with the variant by coordinate and the study by rsID,
then `enrich --offline`). If it reproduces, the enricher's subject roster reads the same join the compiler does
(one function, never a second copy of the rule); a second `enrich` lap keeps the row.

## RM603 — `draft --allele` keeps `*1` by name, which for CYP2C19 is a variant allele, and drops CPIC's reference row `*38`

**Severity** low · **Status** open — **a patch, proposed** (the lead, 2026-12-20, RM595's residual) · **Owner** enricher (`pgx_draft._REFERENCE_ALLELE`, `_selected_alleles`) · *related* RM595, `@draft-allele-filter`

**What was seen.** `draft --allele` always keeps `_REFERENCE_ALLELE = "*1"`, on the reasoning that the reference allele is
defined by carrying no variants. In this machine's CPIC snapshot (`allele_definitions.parquet`, read 2026-12-20) that holds
for most genes but not CYP2C19: its reference row is `*38`, the only allele stating a value at all 43 sites, while `*1`
states one site with a non-reference base. So a filtered CYP2C19 draft keeps a variant allele the author did not ask for
and drops the reference row. The comment beside the constant said keeping `*1` "costs no rows"; RM595's build corrected
it. RM595 itself reads the reference row by shape over the whole gene, before the filter, so the `ref` it fills is right
either way.

**Direction.** The filter keeps the gene's reference row as RM595 identifies it (the unique allele stating every site),
not a name; where no such allele exists it keeps nothing extra and the draft says so. `*1` is kept only when it is that row
or the author asked for it. Tests over a CYP2C19-shaped payload and a CYP2C9-shaped one.

## RM604 — reverse drops a `resolution.csv` placement filed only under a study's lead rsID: it has no carrier in the artifact

**Severity** medium · **Status** open — **a minor, 0.13, decided: candidate (a)** (RM578's reverse half, split off by the lead 2026-12-20; sized by the pm 2026-12-20, 653333926) · **Owner** compiler (`compiler/parquets.py` the studies writer, `compiler/reverse.py`'s carrier list) · *related* RM578, RM539, RM331, `@resolution-reversible`

**The defect.** RM578 (the first patch after 0.12.0) made one join answer "a study names this variant", so a variant
authored by coordinate and a study naming it by its lead rsID are one subject once `resolution.csv` places the rsID there.
The orphan checks and the weights' `effect_unit` read it. Reverse cannot: it rebuilds `resolution.csv` from the parquets'
`resolution_loci` / `proxy_loci` carriers, and a placement filed only under a study's lead rsID, which no variant table
carries, is in none of them. The second lap then reads the variant as not comparable. It stays the strict expected failure
`compiler/tests/test_variant_without_study.py::test_reverse_keeps_the_placement_used_to_name_a_variant[study_only]`.

**Refused, with reasons.** RM578's first build kept it in private parquet footer metadata; the lead refused that (a first
channel of its kind, invisible to `sweep`, dropped by any tool that rewrites a parquet). A manifest field is refused by the
pm (a per-row fact on `extra="forbid"` manifest models, when the parquet already has the shape). Leaving it dropped is
refused by P7: a value that cannot round-trip means the artifact is missing a field.

**Decided (the pm, 2026-12-20): candidate (a).** One more carrier column on `studies.parquet` beside `proxy_loci` (RM331),
with the same `RESOLUTION_LOCUS_DTYPE`, filled for the study's own variant cell when no variant table carries that key,
and read by reverse's carrier list. A new optional parquet column: a minor. If the column is written on every
`studies.parquet` (null where unused), INTEGRATION_0_13 says `artifact.digest` moves on every module carrying studies.

**Tests.** The `study_only` case passes with its `xfail` removed; a third lap is byte-identical to the second; a module
whose studies all name variants a variant table carries is measured before and after for what the column does to its bytes.

**Built (2026-12-22, on the `0.13` branch).** The compiler writes `studies.parquet.variant_loci`
beside `proxy_loci` for a study's own key when no variant table carries it. Reverse restores those
placements before the proxies. The former expected failure passes and the third lap reproduces the
second. Even an all-null column changes the parquet bytes, measured in INTEGRATION_0_13. No footer
metadata or manifest field was added. The enricher's subject collection is unchanged.

**Residuals** none

## RM605 — a site whose study rows state two `effect_unit`s gets a null unit in `weights.parquet`, and nothing in the build says so

**Severity** medium · **Status** open — **a minor, 0.13, decided: one new code, units compared with whitespace collapsed and case kept** (S223, just-dna-curation, 2026-12-20; a new member of `VALID_WARNING_CODES`; sized by the pm the same day) · **Owner** compiler (`parquets._locus_study_facts`; the code in format's `vocab`) · *related* RM332 (the unanimity rule this reports on), RM578 (the other way a unit goes null), RM604, `@warning-code-names-the-finding`, `@parity-by-check`, `@lap-stable-means-a-property-of-the-module`

**The defect.** `weights.parquet`'s `effect_unit` is the unit every supporting study row that states one agrees on, and
null when two disagree (RM332, PT2 §3 item 17's unanimity default, never a guess). The rule is right and stays. What is
missing is any signal: a site whose rows disagree compiles with a null unit and no warning, so a module that adds a second
trait's studies to sites that already had one loses their unit silently. The reporter's module lost it on 25 sites that
carried one in its previous build (375 null-unit sites in all, their count, not re-measured here). `studies.parquet` keeps
every row's unit, so nothing is lost from the artifact; only the derived column goes null, and nobody is told why.
RM332's entry and PT2 considered no warning and refused none: this is a gap, not a reopened decision.

**A null unit has three causes**, and only the second is this item: no supporting row states a unit; two stating rows
disagree; or the join never reached the study at all (a placement filed only under a study's rsID, RM578, open). A
warning for the second must not claim the other two.

**Reproduced** on `main` a6bffbc6, 2026-12-20, `compile --no-resolve`, with this module (`module_spec.yaml` aside):

```
variants.csv
rsid,genotype,state,conclusion,gene
rs10455872,A/A,neutral,Two copies of the common version.,LPA
rs10455872,A/G,risk,One copy of the raising version.,LPA
rs10455872,G/G,risk,Two copies of the raising version.,LPA
rs429358,T/T,neutral,Common.,APOE
rs429358,C/T,risk,One copy.,APOE

studies.csv
rsid,pmid,phenotype_class,population,effect_unit
rs10455872,31413261,EXTREME_SURVIVAL_CC,European,OR per copy
rs10455872,30642433,EXTREME_SURVIVAL_CC,European,mmHg
rs429358,31413261,EXTREME_SURVIVAL_CC,European,OR per copy
rs429358,30642433,EXTREME_SURVIVAL_CC,European,OR per  copy
```

Every `weights.parquet` row of both sites has `effect_unit` null; `studies.parquet` carries all four units; the
compile's warnings name ancestry, the closure and a genotype gap, and nothing about units. `rs429358`'s two units differ
by one doubled space.

**Why a new code.** No member's remediation matches. `fact_rows_contradict` is the nearest: two rows of an
enricher-written table under one merge key, cleared by deleting the wrong row or re-running the pass. Here the rows have
different keys (different PMIDs), both may be right, and the remediation is to standardise a spelling or to accept the
null. `carried`: no, an edit to `studies.csv` clears it. The check needs a `features/` scenario
(`test_feature_corpus`), a line in COMPILER.md's warning catalogue beside the `effect_unit` paragraph, and a row in the
next INTEGRATION file's old-reader table.

**Shape, for the pm.** One warning, aggregated by reason (CLAUDE.md, CPIC's lesson): the count of sites, then the first
few with their competing unit strings quoted, `(+N more)`. Raised wherever `weights.parquet` is derived and by `validate`
too (`@parity-by-check`), and lap-stable: a property of the module, fired on every compile. Two questions it leaves:

1. **Is a spelling variant a disagreement?** `OR per copy` and `OR per  copy` are one unit to a reader. Candidates:
   (a) keep the verbatim comparison and let the warning mark a pair that is equal after case-folding and whitespace
   collapse, as a likely spelling slip: no derived value moves, but the column stays null for a typo; (b) compare
   normalized forms in the unanimity rule itself (D5's direction): the unit survives a slip, but the column must then
   carry one spelling of several, which free-text-verbatim (RM332) does not decide, and every affected module's digest
   moves; (c) two codes, one per remediation (standardise vs. accept), at the cost of a heuristic deciding which code a
   site gets.
2. **"Name the site" at scale.** The reporter asks for the site and the units on each; their module has 375. Aggregation
   with examples is the house rule, so the full list needs a home if they need it: the warning's examples alone, a
   manifest count, or nothing beyond the query a consumer can run over `studies.parquet` (the reply gives one).

**Not asked and not here.** A way to say which study's effect is primary for a site. None exists: `VariantRow` names no
study, and the one field that would have stated a variant's unit directly, `VariantRow.effect_unit`, was cut by the
maintainer on 2026-11-04 before 0.8 (RM332). The reporter offered to ask for it separately; until they do, the warning's
text must not point at a mechanism that does not exist.

**Sized (the pm, 2026-12-20): a minor, 0.13, one code, (b) for whitespace only.** It is a fix: the unanimity rule loses
a value with no word. It is a minor because it adds a warning code, the same ground as RM593 in 0.13.

- **The unanimity rule compares units with whitespace normalized** (D5: anything compared is compared in canonical form).
  That means leading and trailing whitespace stripped and any run of Unicode whitespace, U+2009 included, made one
  space. **Case is never folded.** A unit is case-sensitive (`mU/l` and `MU/l` differ by a factor of 10⁹), so a pair
  differing in case is a real disagreement, and the warning quotes both strings. When the stating rows agree only
  after normalizing, the column carries the first stating row's own spelling in authored row order. That is
  deterministic, because the order is preserved, and it stays verbatim as RM332 asks. This is a corrected derivation
  (P3) on any module with such a pair: `effect_unit` moves from null, declared in the release's derivation record.
- **One code** for what is left, a real disagreement. After the normalization above its remediation is one: make the
  rows agree, or accept the null. So (c)'s two codes would split on a heuristic for nothing (`@warning-code-names-the-finding`).
- **The list lives in the warning only:** the site count, then the first few sites with their unit strings quoted,
  `(+N more)`. No manifest field, which would add a member to an `extra="forbid"` model for what `studies.parquet`
  already answers. The query over `studies.parquet` goes in COMPILER.md's warning catalogue beside the code.
- The warning claims only the second cause. A site with no stating row, or one the study join never reached (RM578's
  shared join, landing in the patch), raises nothing from this check. A test covers each of the three causes.

**Built (2026-12-22, on the `0.13` branch).** The study join compares units with Unicode whitespace
collapsed and case preserved. On agreement `weights.parquet` carries the first stating row's spelling
in authored order. On disagreement the column stays null and the shared pre-flight emits one
`study_effect_units_disagree` warning with the site count and quoted examples. Missing units and
unmatched studies raise no such warning. COMPILER.md gives the full query. No primary-study selector,
authored field or manifest count was added. The release cut owns the derivation record.

**Residuals** RM639 (report disagreements first exposed by the deprecated `ensembl_cache` fill after pre-flight). RM604 already tracks the placement lost on reverse when only a study lead carries it, which can also lose this warning.

## RM606 — the `gwas` pass fails a whole run when one 500-row page outlasts its 30 s timeout, and writes nothing for the subjects it already fetched

**Severity** high · **Status** open — **a patch, decided** (found by the pm's D23 probe, 2026-12-20; sized by the pm the same day); **its minor half, `GwasResult.unanswered`, in 0.13** (the pm, 2026-12-20, on the lead's question) · **Owner** enricher (`gwas.GwasCatalogClient`, `gwas.enrich_gwas`) · *related* RM428, RM354, `@client-exception-contract`, `@enrich-is-a-transaction`

**What was seen.** On 2026-12-20 a 500-row page of `/gwas/rest/api/v2/associations?rs_id=rs10455872` took 33 s, three
times running, against `GwasCatalogClient`'s 30 s timeout. `just-dna-enricher gwas` on the `longevity_studies`
reference example wrote nothing. With the timeout at 180 s the same module took 39 minutes and 2,204 requests. By the
code, a timeout on any subject discards the subjects already fetched, since nothing commits before the end. rs429358
(1,468 associations) was never tried at 30 s. **The threshold is not a count:** the same run fetched rs4149056's 382 associations through the CLI at 30 s, and only rs10455872 failed, on one day, against a host whose HTTPS flapped on 2026-12-15. So it is a slow page, not a size the pass cannot reach. The discard is read from the code (pm, 2026-12-20): `association_pages` raises out of `enrich_gwas`'s subject loop, which catches nothing, and the table is written only after the loop. The detail is in
`docs/probes/GWAS_CATALOG_BULK.md` § 5.

**Direction.** Two repairs and a text fix, all in the patch.

1. A timeout is a page that came back too slowly. It must not fail the subject on its first try. Either raise the read
   timeout to a measured ceiling, or ask that page again at a smaller `size`, the way RM428's refused first page is
   asked again. The builder measures which, and says so.
2. A subject the pass could not ask is could-not-ask (`@unreachable-not-absent`). It writes no row and is named. The
   subjects already answered are kept, not discarded. **The builder first reads how the sibling passes (`frequencies`,
   `gene_metrics`) treat one subject's outage, and follows them.** If they also fail the whole run on purpose
   (`@enrich-is-a-transaction`), this repair leaves the patch and is filed as its own item for the pm.
3. The module docstring: `/gwas/rest/api/v2/metadata` now states the release (`data_release_date`); rs4149056 carries 382
   associations as of 2026-12-20, not 386; the `rs_id=` search matches the linked SNP, not the risk-allele text.

**Tests.** A stub transport whose page outlasts the timeout once: the subject is answered on the retry. One that always
outlasts it: the subject is named as not asked, and the others are written.

**Built (2026-12-20, patch half).** Association pages get a 60 s read timeout by default.
The probe measured 33 s for one page and found no row-count threshold, so retries keep the same
page size and offset. Each attempt counts. As with one unanswered gnomAD alias, best effort adds
no rows for a timed-out rsID and commits the other answers together. The warning and CLI give the
total and capped examples. The CLI counts these rsIDs separately from `missing`. The public field
`GwasResult.unanswered` is RM606's minor half in 0.13 (pm, 2026-12-20). An exhausted page timeout
still stops a strict run before it writes. The docstring now
records the metadata release field, the December count for rs4149056 and the linked SNP search.
The release lookup and the first-page 400 fallback are unchanged. Tests used a stub transport.

**Residuals** RM606's minor half, `GwasResult.unanswered` (0.13, in this entry), and RM614 (the GWAS strict gate for unusable
associations, p-value underflows and unreadable effects comes after the table and licence commit).

**The field is the minor half (the pm, 2026-12-20, on the lead's question 653352581).** The build named the timed-out
rsIDs in a new public `GwasResult.unanswered: list[str]`, the shape of `FrequencyResult.unanswered`. RELEASE_CYCLE's
patch rule names a new field as minor scope that never lands on `main`, and the sibling field itself shipped in a minor
(RM361, v0.8.0). So 0.12.1 ships the patch with the warning (total and examples) and the CLI's separate count, and the
field goes to 0.13, same name and shape as the sibling.


**Built (2026-12-22, minor half, on the `0.13` branch).** `GwasResult.unanswered: list[str]` is public, with a
default, replacing the private attribute 0.12.1 carried; `enrich_gwas` fills it and the CLI reads it, its output
unchanged. Built by the lead from the field as first built (1d9c26c2) onto the current pass, RM614 and RM616 included.
Both halves are now built. **Residuals** none for the minor half.
## RM607 — an offline GWAS Catalog lane: the `gwas` pass answers from a stated release under `--offline` (D23)

**Severity** medium · **Status** open — **a minor, the even minor after 0.12, decided** (the person, 2026-12-20, D23; its shape goes to that minor's interview with the pm's default) · **Owner** enricher (a new lane `gwas_catalog`, `gwas.enrich_gwas`) · *related* D23, RM90, RM354, `docs/probes/GWAS_CATALOG_BULK.md`, `CACHE_SURFACE.md`

**What D23 asks.** Today `gwas --offline` means nobody is asked. The Catalog publishes its curated associations as bulk
files, and the probe (`docs/probes/GWAS_CATALOG_BULK.md`) compared them with the live pass on three reference modules,
2,985 associations at the same release.

**What the probe settled.**

- **Only the experimental parquet export carries `association_id`**, the table's whole key (`GwasEffectRow._KEY_FIELDS`).
  The association TSVs do not. Through the parquet, every field equals the live pass on every shared key, after two
  normalisations.
- **The two normalisations change the online pass too.** Multi-trait `trait_efo_id` and `trait` must be sorted, since
  the API and the files serve different orders, and the parquet's Float32 `effect_size` is read through its shortest
  decimal. Sorting moves `gwas_effect_signature` on any committed table with a multi-trait row. This is a corrected
  derivation, declared (P3).
- **Ancestry comes from the ancestry TSV** with a comma split that respects parentheses, and equals the API's on every
  probed row.
- **No file states its release.** The label comes from the release directory, or from `/v2/metadata` asked at build
  time, into `release.json`.
- **The terms are the EBI Terms of Use**, which `GWAS_CATALOG_TERMS` already records.
- **The comparison's limit:** none of the 2,985 rows compared was a haplotype (`; `), an interaction (` x `) or a
  merged-rsID row. The equality above does not cover them, and the on/off-lane test includes one of each.

**For the interview: the lane's source.** (a) the parquet: one release behind, experimental, with no update schedule.
(b) the current TSV, with `association_id` joined from the parquet on a content tuple: a row newer than the parquet
gets no id and is withheld, never keyed another way. In either case, (c) ask EBI for an id in the TSV or a scheduled
parquet. **The pm's default: (a) with (c).** It is the only one whose rows merge with online rows as they are, and (b)
lags the same way for every new row. **Decided by the pm, 2026-12-21: (a) with (c).** Not a fork for the person: (b) withholds every row newer than the
parquet just as (a) does, so it buys no currency and costs a content join (the desk's question gate said so, filing it
under interview #909). The TSV's `P-VALUE (TEXT)` context, filled on ~73k associations that the API
leaves empty, is a second question: a new optional column, defaulting to no.

**Build.** The `CACHE_SURFACE.md` checklist whole: builder, `release.json`, `ensure`, `cache status`. A test runs the
pass on and off the lane over one fixture release and asserts equal rows.

## RM608 — draft `gwas_effects.csv` rows by gene or by trait from the GWAS Catalog lane, not only for the variants a module names (D23)

**Severity** low · **Status** open — **a minor, the even minor after 0.12, decided** (the person, 2026-12-20, D23; its shape goes to that minor's interview with the pm's default) · **Owner** enricher (a drafting provider over the `gwas_catalog` lane, `drafting.DRAFT_PROVIDERS`) · *related* D23, RM607 (the offline lane), `docs/probes/GWAS_CATALOG_BULK.md` § 4, `DRAFTING_MATURITY.md`

**What D23 asks.** A query by whole gene or by trait. It drafts variants and their effects into a module, which makes it
a drafter, not an enrich pass. It reads RM607's lane.

**What the probe measured.** A gene has three readings that disagree: mapped inside the gene, an intergenic flank
(`UP - DOWN`), or author-reported (empty on 78% of rows). They give APOE 3,068, 1,611 and 407 rows, and the
association count follows the number of studies, not loci (APOE's 3,068 name 20 rsIDs). A trait is matched by exact
EFO id only, since the files carry no ontology closure. A trait is large: LDL cholesterol is 18,422 associations over
4,736 rsIDs.

**For the interview.**

1. Which gene reading. **Default: mapped inside the gene only.** The flank and the reported reading are flags the author
   asks for, and each row says which reading drew it.
2. A trait query matches the exact id with no children. A limit the author sets bounds the row count, and an
   over-limit draft refuses rather than truncating.
3. Haplotype (`; `) and interaction (` x `) rows: drafted only if every SNP is placeable, otherwise counted and named.

**Build.** The drafting rules (`@draft-appends`, `@drafting-scaffold`, a `SourceRow` per drafted table) and
`DRAFTING_MATURITY.md`'s patterns, read before the provider is written.

## RM609 — the GWAS Catalog's harmonised summary statistics, fetched per study, as a derived table of their own (D23)

**Severity** low · **Status** open — **a minor, the even minor after 0.12, decided** (the person, 2026-12-20, D23; its shape goes to that minor's interview with the pm's default) · **Owner** enricher (format for the new row model) · *related* D23, RM607 (the offline lane), `docs/probes/GWAS_CATALOG_BULK.md` §§ 4 and 6, `@a-hosts-terms-are-not-its-contents-terms`

**What D23 asks.** The harmonised summary statistics: per-variant effects with standard errors, both alleles,
positions, and the non-significant results a curated table cannot hold.

**What the probe measured.**

- 169,012 studies have harmonised files, about 500 MB each and ~90 TB in all, so a lane can only fetch per study.
- There are two layouts: GWAS-SSF v1.0 and the legacy `hm_*` columns. Both are GRCh38.
- Harmonisation reorients alleles in place. HFE C282Y is curated as `G`, a decrease, and harmonised as effect `A`,
  +0.4635.
- **The terms are per study**, on the study record (`terms_of_license`), not in the file's YAML. 14% of studies with
  summary statistics are under EBI terms rather than CC0, and 11 say only "Please Refer to ReadMe File", which is the
  unknown arm.
- A sumstats row has no association id and may state a null, so it is not a `GwasEffectRow`.

**For the interview.**

1. **A new derived table**, one row per (study, variant), keyed by study accession and the variant's allele-aware key.
   It is filled only for the module's own variants from the studies an author names. **Default: yes.** Not a bulk
   mirror.
2. **Each study's licence is written as its own `SourceRow`** (`@a-hosts-terms-are-not-its-contents-terms`). A study
   with no named licence warns and never gates (`@no-named-licence`).
3. **The allele orientation is stated per row**, never silently flipped to match a curated row.
4. **Whether `standard_error` on `gwas_effects.csv` is filled from a sumstats row of the same study and allele.**
   Default: no. The two tables stay apart, and a consumer joins them.

## RM610 — `enrich_expression` has no plan-only path: a dry run queries the Atlas, and a no-page stand-in reads the no-candidates warning

**Severity** low · **Status** open — **a minor, 0.13** (S224, just-module-creator, 2026-12-20; sized by the pm 2026-12-20: a defect reported while integrating 0.12.0, so 0.13 under D24, and the `plan_only` shape) · **Owner** enricher (`expression.enrich_expression`, the `alphagenome expression` command) · *related* RM220 (`offline` outranks an injected client), RM433, `@unreachable-not-absent`, `@flag-means-same`

**The defect.** A caller who wants to know what an expression run would ask and what it would cost, without asking, has
no way to get it. `offline=True` returns before the interval is resolved, so it gives no plan. `write=False`, which our
own `--dry-run` maps to, still queries; the docstring prices a whole gene at about 50 minutes. The consumer's stand-in
is a client that returns no pages. That gets `result.interval`, then takes the `@unreachable-not-absent` branch and
appends "the Atlas attributed no scored variant in …", which is false on a run that asked nothing. Their dry run drops
that warning by its prefix, and a test pins the prefix: they are matching our prose.

**Reproduced** by reading at `main` 49098e42: `expression.py`, the `if offline:` return (before `_resolve_interval`), and the
`if not result.candidates:` branch after the page loop. `alphagenome_commands.py` passes `write=not dry_run`.

**The repair, either of the two the consumer names.** A plan entry point that resolves the interval and returns what
would be asked (the interval, `min_score`, `max_rows`, the cost note `_cost_note` already logs) and stops before the
first page. Or a `plan_only` argument (not `dry_run`, which here already means "query, don't write"; reusing it
would give one flag two meanings, `@flag-means-same`) that skips the query and the no-candidates warning and leaves
`result.skipped` false with `candidates` 0. The declared-use gate and the build-mismatch check should still run, so
a plan says what a real run would refuse. Our own `--dry-run` help ("Report what would be written without writing
it") is true and stays; a `--plan` beside it is the CLI half. Not asked, and wrong: changing the no-candidates
warning, which is right for a real query.

**Sized by the pm (2026-12-20): 0.13, the `plan_only` argument.** S224 came from just-module-creator's integration of
0.12.0, so D24 puts it in 0.13 and 0.13 does not cut without it. Of the two shapes, the argument: it keeps one function
whose gates run in their real order, where an entry point would restate that order beside it, and it is one entity
fewer (the maintainer's standing rule, 2026-11-04). What it must do:

- **Stop where the first page would be fetched.** Everything before it runs as in a real run: the declared-use gate,
  the interval's resolution, the build-mismatch check, the missing-client refusal. So a plan refuses what the real run
  would refuse, and says why in the same words.
- **Honour it under `offline`.** A plan asks nothing, so `offline` does not skip it; the offline skip stays on the
  query. Today `offline` returns before the interval, which is why the consumer had no plan at all.
- **Say on the result that it was a plan.** A new `planned` field, true, beside `skipped` false and `candidates` 0, so a
  plan cannot be read as a query that found nothing: nobody asked is the third state (`@unreachable-not-absent`). The
  cost `_cost_note` computes goes on the result as a field too, not only into the log (`@dont-discard-computed`), so
  the consumer stops matching our prose.
- **CLI**: `--plan` beside `--dry-run`, whose meaning does not change.

Rejected: the entry point (a second body to keep in step with the first), and reusing `dry_run` (`@flag-means-same`).

**Built (2026-12-22, on the `0.13` branch).** `enrich_expression(..., plan_only=True)` runs the writing
checks through client availability even offline. It sets `planned` only on reaching the point where a
query would start. It opens no connection, requests no page and writes nothing. Plans and queries
return `estimated_snvs` and `estimated_seconds` for the resolved interval. `alphagenome expression --plan`
prints the interval, threshold, cap and cost. The query behind `--dry-run` alone and the warning for a
real empty answer are unchanged.

**Residuals** none.

## RM611 — `draft_model_terms` drops its append report, so a re-run and a supplement that now disagrees with the file both read "0 terms added"

**Severity** medium · **Status** open — **a minor, 0.13** (S225, just-module-creator, 2026-12-20; sized by the pm 2026-12-20: a defect reported while integrating 0.12.0, so 0.13 under D24) · **Owner** enricher (`prs_supplement_draft.draft_model_terms`, `SupplementDraftResult.lines`) · *related* `@draft-appends`, `@match-on-is-per-batch`, DRAFTING_MATURITY ("a copy drifts toward its author's mental model"; no common `DraftResult`)

**The defect.** `draft_model_terms` calls `append_partial_rows`, which returns `added`, `already_present`, `differs`
and `invalid`. `SupplementDraftResult` keeps `len(report.added)` only; `already_present` is read once, for the
outcome's `covered`. So `lines()` says "0 terms added" on a lap that matched every row, and the same words on a
lap where the supplement now disagrees with what the file holds. A row the append refused as `invalid` is not shown
either. The clinvar, pubmind and strchive providers keep their reports on the result; this one is the outlier.

**Reproduced** through the CLI, `--offline`, three laps over a two-row supplement at `main` c053e80e: lap 1 "2 terms
added"; lap 2, the same file, "0 terms added"; lap 3, rs2's weight moved from 0.2 to 0.3 in the supplement, "0
terms added" again, while `model_terms.csv` keeps 0.2 and nothing names the difference. Our own
`test_laps_and_compile` pins "0 terms added" on a lap whose drafted row differs from the stored one.

**The repair.** Carry the report (or its four counts with examples bounded as `examples()` already bounds them) on
`SupplementDraftResult`, as a new field, and let `lines()` name `already_present`, `differs` and `invalid` when
any is non-zero, a `differs` line naming the rows. Reporting only: a drafter appends and never mutates
(`@draft-appends`), so a differing row stays as it is and the operator decides. Additive, so a minor; the `lines()`
wording alone moves no surface, but it needs the field.

**Sized by the pm (2026-12-20): 0.13.** S225 came from just-module-creator's integration of 0.12.0, so D24 puts it in
0.13. The field follows the shape the clinvar, pubmind and strchive results already carry, so this provider stops being
the outlier; a common `DraftResult` (DRAFTING_MATURITY's largest gap) is not folded in here. `test_laps_and_compile`'s
pinned "0 terms added" on a differing lap is the test that changes: it then pins the `differs` line naming rs2.

**Built (2026-12-22, on the `0.13` branch).** `SupplementDraftResult.report` keeps the term append's
`DraftReport`. The provider reads matches back by the append's `match_on` and moves a row from
`already_present` to `differs` when the supplied cells disagree by canonical key. Only the provider
knows which cells it filled from the supplement. Comparing every partial in the shared appender
would flag author decisions and source release labels on repeat runs (RM562). `lines()` shows
nonzero match, difference and invalid counts, with bounded examples of the differing rows and both
values. The three-lap test names rs2 and leaves its stored weight at 0.2. The shared appender and
the other providers are unchanged.

**Residuals** none.

## RM612 — `cache verify` skips the `.env` that `cache status` reads, so a lane named only there verifies as `absent` and the command exits 0

**Severity** high · **Status** open — **a patch, proposed** (found answering S226, just-module-creator, 2026-12-20; a fix to an existing command); **its minor half in 0.13** (sized by the pm 2026-12-20: a public `verify_lanes`, D24) · **Owner** enricher (`cli/cache_commands.cache_verify_`, `caches._ladder_dir`, `download.verify_lane`) · *related* RM541 (the rot `cache verify` exists to find), RM443 (`locations`, `named`), `@credential-where-read`, `@flag-means-same`

**The defect.** `cache verify` finds each lane's directory with `_ladder_dir(lane, named=True)`, which reads the
lane's variable from the process environment and passes `load_dotenv_file=False`. `cache status` calls `lane_status()`
with no `locations`, so every lane is unnamed: its resolver loads the nearest `.env` first, then `_ladder_dir(named=False)`.
The comment above the verify call says "the same lookup location as status"; it is not. A lane whose variable is set
only in `.env` is reported `present` at that path by `status` and verified at the default directory by `verify`. When
nothing is there, verify prints `absent`, every total 0, and exits 0: the rot detector passes over a cache it never
read. In one process the answer also depends on order. Verify after anything that loaded `.env` (status's resolver
does) reads the right path; verify alone does not. That is a wrapping host's case.

**Reproduced** at `main` c053e80e, from a folder whose `.env` alone sets `JUST_DNA_CIVIC_CACHE` to a present civic
snapshot (variable unexported, `HF_HUB_OFFLINE=1`): `cache status` prints `civic present … civic_01-Nov-2026`; `cache
verify --only civic` prints `civic: absent cannot_say=0 differs=0 equal=0 missing=0`, exit 0. The same variable
exported: verify reads the lane (`cannot_say=1`, the hub offline). In code: `_ladder_dir(lane, named=True)` returned
the default before `lane_status([lane])` ran and the `.env` path after it, in one process.

**Repairs.** (1) Verify resolves each lane through the call status makes, so the two cannot diverge: the unnamed
resolver (`lane.inspect()`, which loads `.env`) and then `_ladder_dir(lane, named=False)`, or `lane_status(lanes)`'s
`looked_in` directly. A test runs both commands from a folder whose `.env` alone names a present lane and asserts one
directory. The comment then holds. (2), the reverse, status stops reading `.env`: wrong, since `lane_status`'s docstring
promises that reading to every caller without `locations`, and hosts rely on it. With (1) landed, `verify_lane`'s
docstring gains the sentence S226 asked for: `lane_status(lanes=[lane])[0].looked_in` is the directory `cache verify`
reads. Written today, that sentence would pin the divergence. **The minor half**, for the pm: a public call that
returns the directory without inspecting and sizing the snapshot (a `lane_dir(lane)`, or a `verify_lanes(names)` doing
what the command does), so a host wrapping verify reaches no private name.

**The minor half, sized by the pm (2026-12-20): 0.13, a public `verify_lanes(names)`.** S226 came from
just-module-creator's integration of 0.12.0, so D24 puts it in 0.13; the patch half does not wait for it. The command
then calls `verify_lanes` and nothing else, so the command and the call a host wraps are one body and cannot diverge,
which is the defect this item is. Each lane's result names the directory it read, so the consumer's question (which
directory) is answered on the result. Rejected: `lane_dir(lane)`. It would be a second public way to resolve a lane,
beside `lane_status`'s `looked_in`, and a host pairing it with `verify_lane` would rebuild the command by hand, which
is how the two lookups drifted apart here.

**Built (2026-12-20, on the `main` branch).** The patch half shares the unnamed lookup with status.
For each selected lane, `lane.inspect()` loads `.env` before `_ladder_dir(lane, named=False)` reads
the override. Taking the full status would read `release.json` into memory before verify streams it.
`verify_lane` documents the directory. The CLI tests check a snapshot named only
in `.env` and compare verify in a fresh process with verify after status. Status keeps its
`.env` lookup. This patch adds no public call.

**Built (2026-12-22, on the `0.13` branch).** The minor half adds `caches.verify_lanes(names)`.
`cache verify` calls it for selection, the unnamed lookup and verification, including repair.
Each `LaneVerification` returns the lane, the directory in `looked_in` and the file verdicts.
An absent lane keeps its path. A lookup that fails before returning a path leaves it unknown
and reports why. No separate `lane_dir` was added. CLI output and exit codes are unchanged.

**Residuals** none

## RM613 — a host's skip keeps a `ran` record from an uploaded `verification.json`, so a host's attested document carries a check it never ran

**Severity** medium · **Status** open — **a minor, 0.13, candidate 4** (S227, just-dna-registry, 2026-12-20, found while it integrates 0.12.0 on its branch `0.39`; sized by the pm 2026-12-20 under D24; candidate 3 parked) · **Owner** format (`verification.merge_records`) + enricher (`verification.record_verification`, `enrich()`) · *related* RM72, RM423, RM424, RM284, RM527, RM586

**The gap.** RM72 lets a skip keep an earlier `ran` record while the document's binding still holds. For an author that
earlier record is their own run. A host that enriches an uploaded module cannot tell its own earlier run from a
document the publisher wrote, because the binding is `module_binding(authored_input_entries(spec_dir))`, which anyone
holding the files computes. So each check the host's run *skips* (`nothing_to_check`, `not_requested`, `offline`, …)
keeps the publisher's record, and the rewritten document carries the host's `producer` at the block level over it. The
record's own `producer` stays whatever the publisher wrote, so it marks nothing: a forger writes the host's label.
SCHEMAS.md already says nothing in `manifest.verification` resists a deliberate forgery. The gap is that the library
gives a host no way to tell a record it carried from one its run wrote; today a host can learn it only by the
two-pass workaround below.

**Reproduced** at `main` 2b49683e through `enrich(offline=True)` over a one-row `variants.csv` module, with an
uploaded document holding `clinical_significance` `ran(subjects=999, findings=0, detail="everything is perfect")` and
`acmg_secondary_findings` `ran(subjects=5)`, both with `producer="publisher-tool 9.9"`, bound to the module's own
bytes. No `clin_sig` in the module: the host's own record is `skipped=nothing_to_check` (RM527), and the published one
is the forged `subjects=999`. With `clin_sig` and `verify_clinsig=False`: the host's own record is
`skipped=not_requested`, and the forged one publishes. RM586 does not reach it: `nothing_to_check` displaces only a
`ran` with zero subjects and zero findings. Not run here: the 0.11.0 arm, the registry's publish path, and any check
but `clinical_significance` (the merge is per check, so every skip reason of every check is the same case).

**The reporter's addendum (same day)** measured it at the library alone on 0.11.0 and 0.12.0: a `ran` then a skip
over the same bytes keeps the `ran` for `nothing_to_check`, `unsupported`, `not_requested` and `no_reference`. So it is
RM72 as designed, for any check, on both releases; RM527 only adds a skip a host now writes. And RM72 is doing real work
on their box: an author's `rsid_currency` (288 subjects) legitimately survives the server's `not_requested`. Any repair
that lets a host's skip replace the upload throws that away.

**What a host can do today, keeping RM72 and knowing what was carried** (probed on both arms, 2b49683e): set the
uploaded `verification.json` aside, run `enrich()`, read the records its document now holds (the run's own), put the
upload back, and pass those records to `record_verification`. The result is the RM72 merge a plain run would write,
under the host's binding, and it verifies; every record not equal to one of the run's own was carried from the upload
(here `clinical_significance` `subjects=999` and `acmg_secondary_findings`), so the host can present those as the
publisher's claim. One more proof-of-work, no roster. A host that wants its own run to stand for every check it puts
stops after `enrich()` and passes `record_verification` only the uploaded records whose check is not among the run's,
which discards the author's real answers wherever the host skipped. Both rely on `enrich()` writing a record, skip or
not, for every check it puts, which held on this module and is not shown for every module shape.

**Candidates.**
1. **A host switch on `record_verification` and `enrich()`** (the reporter's first lean): a keyword saying the earlier
   document is not this caller's own, under which a record this run put replaces any earlier record of that check,
   skip or not. A new keyword with today's behaviour as default, so a minor. It discards the author's real answer
   wherever the host skips, which the addendum measured as a real cost. It also has to answer `merge_records`'
   "`existing_still_binds` is not a knob": that sentence is about whether the bytes moved, and this is a second axis,
   whose run the earlier document records, which the binding cannot say.
2. **The host strips the records of the checks it runs before enriching** (the reporter's fallback): the same cost as
   1, and it needs a roster, which the second workaround above reads off the run instead.
3. **Say on the record which run wrote it** (the addendum's lean): a field `merge_records` sets on a record it kept
   rather than wrote. A new optional field on a published model, so a minor; outside the fact set like `producer` and
   `checked_at`, or every carried record moves `verification.signature`. **An old-reader break**: `VerificationRecord`
   is `extra="forbid"`, so a 0.12 reader refuses a document carrying the field, as 0.7's `producer` did
   (INTEGRATION_0_7); candidate 4 carries no such cost. Its meaning is relative to the last write, so
   an author's own re-run marks their own earlier answer carried too, and a compiled manifest publishes that.
4. **Return the run's own records on `EnrichmentResult`.** The host learns what 3 records without a published field,
   and without the set-aside dance. Enricher only, a minor (a new field on a result). It tells only the caller, so a
   reader of the compiled manifest elsewhere still cannot tell carried from attested; that is the question 3 answers
   and 4 does not.
5. **`nothing_to_check` always displaces a `ran` while the bytes bind.** Rejected as the fix: it closes the RM527 arm
   only, and the addendum shows the same case under four skip reasons.

**Not blocking the registry's 0.12.0 integration** (its correspondence seat, 2026-12-20, 653349913): its pm ruled
the case out of `0.39`; a registry patch presents a check record as the publisher's word unless its run wrote it,
never strips an upload, and marking which records its run wrote is a later registry minor, by the workaround or by
this item's pick. So D24's gate on 0.13 does not wait on RM613.

**Sized by the pm (2026-12-20): 0.13, candidate 4; candidate 3 parked.** S227 came from the registry's integration of
0.12.0, so D24 puts it in 0.13. `EnrichmentResult` returns the records this run wrote, skip or not, for every check it
put; the host's question (which records did my run write) is answered without the set-aside dance, and the RM72 merge
an author relies on is untouched. It is exactly what the registry's patch needs to present the rest as the
publisher's word. A test runs both of this entry's arms and asserts the run's own records, set-equal, against the
merged document's. Why not 3 now: it breaks every 0.12 reader of a document carrying the field (`extra="forbid"`),
and its meaning is relative to the last write, so an author's own re-run would publish their earlier answer as
carried. Why not 1, 2 or 5: each discards the author's real answers wherever a host skips (1, 2), or closes one skip
reason of four (5). **Candidate 3 unparks when** a reader of a compiled manifest it did not enrich (the lite app, a
registry page) asks to tell carried records from attested ones; then the field's old-reader cost goes to that
minor's interview.

**Patch half, shipped with the answer to S227:** ENRICHER.md states that a host enriching over a document it did not
write keeps that document's records of every check its run skips, and gives the first workaround above.

**Built (2026-12-22, on the `0.13` branch).** Candidate 4. `EnrichmentResult.own_verification_records` holds
the checks this run put, including skips, in document order. The writer settles their witnesses in the same
pass as the records it publishes. Comparing whole records identifies what the merge kept from the upload.
Both skip cases above are tested with the upload absent, binding and stale. The RM72 merge is unchanged.
Candidate 3 stays parked under the condition above. A reader with the manifest alone still cannot tell.

**Residuals** none.

## RM614 — the `gwas` pass refuses its other `strict` findings after it has committed the table and its licence row

**Severity** medium · **Status** open — **a patch, decided, the next on `main`** (the lead, 2026-12-21, RM606's residual; sized by the pm 2026-12-21: read in the code, the `strict` raise at the end of `enrich_gwas` runs after `_write_gwas_csv` has committed the table and, through `before_commit`, its licence row, so a refused run leaves both, against `@enrich-is-a-transaction`. A real run reaches it: the `pvalue: 0.0` underflow is one the Catalog really publishes (`@no-named-licence` in AGENT_NOTES) and `--strict` on any module that meets one refuses after writing. The fix moves a decision the pass already makes ahead of its commit, the shape RM606 just built, with no new field or code. It rides 0.12.1 only if built before that cut and never holds it; the stub-transport test asserting the bytes stays the acceptance) · **Owner** enricher (`gwas.enrich_gwas`) · *related* RM606, `@enrich-is-a-transaction`, `@licence-row-inside-the-commit`

**What was seen.** RM606's build (the first patch after 0.12.0) made a page read timeout under `strict` raise before
`gwas_effects.csv` or its licence row is written. Its builder reported that the pass's other `strict` refusals (an
association it cannot use, a p-value that underflows, an effect it cannot read) are raised after that commit, so a refused
`strict` run leaves the table it refused written (`@enrich-is-a-transaction`: a refused `strict` run commits nothing).
**Unchecked:** the lead has not reproduced it.

**Direction.** Reproduce first, with a stub transport serving one unusable association under `strict`. If it
reproduces, every `strict` gate of the pass decides before the commit, as RM606's does, and the test asserts the bytes:
no table and no licence row written by a refused run.

**Built (2026-12-21, on the `main` branch).** Reproduced all three refusals with a recorded association
beside one the pass could keep. The strict decision now precedes the writer and its licence callback.
Tests compare the CSV bytes on fresh and previously enriched modules and check that best effort still
writes the usable rows. Neither the findings nor the timeout policy changed.

**Residuals** RM617: the three GWAS warnings still describe rows as recorded even when strict mode
refuses the write.

## RM615 — `SupplementDraftResult.groups` holds four kinds of group under one mapping, and only the stub reasons are public, so a caller cannot tell a written term from a refused one

**Severity** medium · **Status** open — **a minor, 0.13, decided: candidate 3, built with RM611** (S228, just-module-creator, 2026-12-21, found while it integrates 0.12.0 on `build/adopt-0.12`; sized by the pm 2026-12-21: a consumer already miscounted a written term as refused, so D24 puts it in 0.13. A new public vocabulary and a mapping on the result are minor, not patch. Candidates 1 and 2 each leave a hole this entry names (an open refused set classified by complement; counts with no kind per group), so 3 is the complete repair and no fork for the person. Built with RM611 because both change `SupplementDraftResult`; neither waits on the other) · **Owner** enricher (`prs_supplement_draft.SupplementDraftResult`) · *related* RM611, RM542, `@warning-text-is-api`, `@lookup-with-a-default-hides-a-new-member`, DRAFTING_MATURITY ("no common `DraftResult`")

**The gap.** `SupplementDraftResult.groups` maps a name to the terms under it, and the names are of four kinds: the
arm a term was drafted under (`forward`, `flipped`, `no_witness`, and the eight `PRS_SUPPLEMENT_STUB_REASONS`), a
refusal (`_refuse`'s reasons, counted in `refused`), a drop (`zero coefficients dropped`), and a note on a term that
also sits under its arm (`indel event needs review`). Only the stub reasons are public. A caller that wants the
drafted, refused, dropped and noted terms apart has to know the other names by heart, and the refusal names are an
**open set**: `_parse` spells one as `invalid {field}` from pydantic's error location, so no public frozenset can
close it. just-module-creator's wrapper counted the note group as withheld, so a written F508del term showed as
refused.

**Reproduced** at `main` ec3a0ba5 (0.12.0's `prs_supplement_draft.py`, unchanged since the tag), through
`draft_model_terms` with the suite's own Ensembl stub, five rows: a forward SNV, a flipped indel, a zero coefficient,
a non-ACGT allele and an unplaced rsID. `groups` came back with six entries for five rows: `rs2` under both `flipped`
and `indel event needs review`. `refused` 1, the zero drop counted apart, the unplaced term under a stub reason. Read
from the code and not reproduced: the note is appended (line 376) before the `invalid term` check (line 384), so by
construction a noted term is not certain to be drafted, though the check re-validates what `_parse` already accepted.

**Not RM611's gap, beside it.** RM611 is about what the append did (`added`, `already_present`, `differs`,
`invalid`); this is about what the drafter decided before the append. The two differ on every lap after the first: on
lap 2 `added` is 0 while `forward` still names the term. Both change the same result object, so they may be built
together.

**Candidates.**

1. **Public name sets** beside `PRS_SUPPLEMENT_STUB_REASONS`: the drafted arms, the note names, the drop names; refused
   is the complement. Cheapest, and what the reporter asked first. Wrong as the whole repair: the refused names stay
   open-ended, so the caller still classifies by complement, and the next note or drop added here lands in the
   caller's "refused" until it learns the new name (`@lookup-with-a-default-hides-a-new-member`, one repository over).
2. **Per-kind counts on the result** (drafted, refused, dropped, noted). The reporter's second ask. Closes the
   counting, but loses which group is which kind, so `lines()` and a caller listing examples still need the names.
3. **The kind recorded where the group is written** (recommended by correspondence; the pick is the pm's): a closed vocabulary
   `SUPPLEMENT_GROUP_KINDS` (`drafted`, `stub`, `refused`, `dropped`, `note`; P6, a frozenset) and a public mapping on
   the result from each group name to its kind, filled at the one site that writes each group (`_refuse` writes
   `refused`; the others name theirs). The counts are then derived, never stored beside it (`@derived-not-stored`),
   and a new group name cannot be written without its kind. `groups` itself is unchanged, so a caller already keyed on
   a literal keeps working.

The `zero coefficients dropped` and `indel event needs review` literals are now read by a consumer
(`@warning-text-is-api`): whichever candidate lands, they are not reworded.

**Tests.** The five-row supplement above: every group name has a kind; drafted + refused + dropped equals
`rows_read`, counted over distinct terms; every noted term is also drafted (or, if the line-384 refusal can be reached
for a noted term, the test that builds it decides which the note follows). A test that writes a group under a name
with no kind fails.

**Docs half, shipped with the answer to S228:** ENRICHER.md's supplement section says which group is which kind
today, and that a noted term is listed twice.

**Built (2026-12-22, on the `0.13` branch).** Candidate 3. Each write to `groups` records its kind in
`SupplementDraftResult.group_kinds` and checks it against `PRS_SUPPLEMENT_GROUP_KINDS`. The five-row
test counts drafted terms including stubs, refusals and drops once each. A review note now follows
validation, so a late `invalid term` refusal carries no note. The test forces that refusal by invalidating
a parsed indel before the second check. The existing group names stay intact. No separate per-kind
counters or closed list of refusal names were added.

**Residuals** RM638 (narrow the empty-tuple absence marker in `test_strand` before assigning the
placement to the Ensembl stub, so mypy can verify the fixture's value type).

## RM616 — since 0.12.1 `enrich_gwas(client=...)` reads the private `_page_requests` off the client it is handed, so a stand-in client that ran on 0.12.0 raises `AttributeError` before its first subject

**Severity** high · **Status** open — **a patch, decided** (S229, just-module-creator, 2026-12-21, found trying 0.12.1 on its adoption branch; a regression 0.12.1 introduced, fixed with no new name and no retype); **its minor half 0.13, decided** (a public page counter and a typed protocol for `client`; sized by the pm 2026-12-21: a consumer's integration of 0.12 found it, so D24 puts it in 0.13, built beside RM544, whose strict type check wants the protocol anyway. The guard over every pass taking an injected client is in scope; if it flags `lookup.py`'s `resolver._loci_from_rows` on an injectable resolver, that read is fixed in the same build rather than filed apart) · **Owner** enricher (`gwas.enrich_gwas`) · *related* RM606, RM428, `@client-exception-contract`

**The defect.** RM606 (0.12.1) counts association-page attempts on `GwasCatalogClient._page_requests`, and
`enrich_gwas` reads it off whatever `client` it was handed (`requests_before = catalog._page_requests`, and
`requests_made` from the difference). 0.12.0 counted from what the client returned: `len(pages)` per subject, plus the
`size_refusals` delta, plus the follows `_LinkCache` missed. A client that is not a `GwasCatalogClient` and carries only
the names 0.12.0 read (`release`, `association_pages`, `follow`, `study_ancestries_url`, `size_refusals`, `close`)
now raises `AttributeError: ... has no attribute '_page_requests'` before the first subject. The parameter is annotated
`GwasCatalogClient | None`, so such a client worked by duck typing; it still worked, for a whole minor, and a patch
broke it. `test_old_reader_breaks` reads vocabularies, not what an injection parameter reads off its argument, so the
0.12.1 cut's "no old-reader break" could not see it.

**Reproduced** at `main` f289a96a (0.12.1) with a stand-in that delegates every public name to a recorded
`GwasCatalogClient` and has no `_page_requests`: the real client's run counts 5 requests, the stand-in's raises.

**Fix (the patch), as triage proposes it; the lead builds it next for 0.12.2, ahead of RM614, and picks the shape** (its default, 653378464: the pass counts its own page attempts and reads no client's private state). A client of ours counts every attempt, as RM606 does. Any other client is counted as 0.12.0 counted
it: the pages it returned, plus the refusals it states, plus the missed follows. So `requests_made` keeps its type and
its meaning for the real client, and a stand-in's run counts as it did on 0.12.0. The cost is one field with two bases
(attempts for ours, pages for a stand-in, which cannot see a timed-out attempt); the docstring of
`GwasResult.requests_made` and ENRICHER.md say so. The reporter's other ask, `requests_made=None` for "not counted",
retypes a public `int` field and is not patch-legal.

**Tests.** A stand-in with only the 0.12.0 names runs `enrich_gwas` and its `requests_made` equals the real client's on
the same recorded payloads (no timeout, so the two bases agree); red on f289a96a.

**The minor half, for the pm.** A public page counter beside `size_refusals` (the reporter's `page_requests`), and a
typed protocol for the `client` parameter, so which names are the contract is written down rather than read off the
code. A guard over every pass that takes an injected client (no private read off it) belongs with the protocol. One
pre-existing read of the same kind, `lookup.py` calling `resolver._loci_from_rows`, is older than 0.12 and not part of
this regression.

**Built (2026-12-21, on the `main` branch).** The patch keeps `requests_made` an integer.
`GwasCatalogClient` counts page attempts. For a stand-in the pass counts returned pages and the
run's size refusals. Both add uncached follows. Recorded replies give the same total on both paths
without retries, and a stand-in cannot report a timed-out attempt. The public client contract stays
with the minor half.

**Built (2026-12-22, on the `0.13` branch).** `enrich_gwas` accepts the six-member `GwasClient`
protocol. The read-only `GwasCatalogClient.page_requests` counts every page attempt. The pass uses
the counter's increase on any client that supplies it and keeps the 0.12.2 calculation otherwise.
The LD pass and `LdClient.pairwise` share the answer store's release observation through the public
`endpoint` and `release()`. `AtlasClient.iter_interval` exposes RM566's page iterator. The expression
pass uses it when available and still stops on the page that exceeds the row cap. `score_interval`
still collects the full answer, which the pass treats as one page for clients offering only that
method. An AST guard checks for private reads on injected clients and resolvers across the enricher
without exemptions. The `resolver` in `lookup.py` is an imported module, so that call stays as it was.

**Residuals** none.

## RM617 — under `strict` the `gwas` pass warns that rows were recorded, then refuses to record them

**Severity** low · **Status** open — **a patch, decided** (the lead, 2026-12-21, RM614's residual; decided by `@one-finding-one-channel`) · **Owner** enricher (`gwas.enrich_gwas`) · *related* RM614, RM606, RM354, `@one-finding-one-channel`, `@warning-text-is-api`

**What was seen.** RM614's build moved every `strict` refusal of `enrich_gwas` ahead of the table's commit, so a
refused run now writes neither `gwas_effects.csv` nor its licence row. Its builder reported that the three aggregated
warnings for the escalated findings still fire first, and each says the rows were kept: "the associations are
recorded in full" (a p-value underflow), "every usable association was still recorded" (an association with no id),
"the rows are recorded with every other column" (an unreadable effect). Under `strict` the same run then raises
`GwasError` and records nothing, so the log says two contradictory things about one finding.

**The rule it breaks.** `@one-finding-one-channel`: under `strict` an escalated finding is an error only, never also a
warning. The `strict` error already states all three counts. The warnings predate RM614 (the raise was already at the
end of the function in 0.12.0); RM614 made the contradiction sharper, since nothing is written now.

**The fix.** Decide `mode == "strict"` before the three warnings: under `strict`, with any of the three counts
non-zero, raise the existing error and emit none of the three warnings; under `best_effort`, warn exactly as today.
The size-refusal and unanswered warnings are not escalated findings and stay in both modes. The warning texts do not
change, so `enricher/tests/emitted_texts.py` and every pinned fragment hold; a test asserts, per finding kind, that a
`strict` run logs no warning carrying that kind's pinned fragment and raises, and that `best_effort` still logs it.

**Built (2026-12-21, on the `main` branch).** Moved the three aggregate warnings below the existing
`strict` refusal in `enrich_gwas`. For each finding, the test checks that `strict` raises without the
warning and `best_effort` logs it once, both with and without an existing table. The warning texts,
page-size and timeout warnings, and file writes are unchanged.

**Residuals** none.

## RM618 — a local Ensembl or ClinVar snapshot whose table lacks a column the reader needs raises duckdb's raw `BinderException` from the public readers, where a missing table raises the lane's typed error

**Severity** low · **Status** open — **a patch, decided** (S230, just-module-creator, 2026-12-21, found building its RM148 on `build/adopt-0.12`; a better diagnosis on a path that already fails, with `enrich`'s verdict unchanged under the recommended candidate; sized by the pm 2026-12-21: candidate 1 for both lanes, the Ensembl `.duckdb` core and parquet directory and the ClinVar parquet directory, a patch on `main` after 0.12.2, not urgent: it adds no name, and the fatal arm of `enrich` takes the typed error as it took the raw one) · **Owner** enricher (`resolver._open_reference`, `clinvar._connect`) · *related* RM505, RM489, RM616, `@client-exception-contract`

**The defect.** `resolver._open_reference` checks that a `.duckdb` core has an `ensembl_variations` table
(`_has_ensembl_table`) and raises `EnsemblReferenceError` when it has none, but never checks its columns; a parquet
snapshot directory is checked for files, never for columns. A relation that lacks a column the reader selects then
fails in the first query, as `duckdb.BinderException`, and `parquet_reads.reading_snapshot` passes it through
unchanged on purpose (its docstring: "a foreign schema stays its own failure"; RM505 translated only read failures).
So two cores damaged the same way, a wrong schema, raise two unrelated types, and the second is catchable only by
importing DuckDB. `variants_in_region`'s docstring promises `EnsemblReferenceUnavailable` for a corrupt core.

**Reproduced** at `main` 57e1ad97, no network (probe `s230/probe.py` in correspondence session 5dcb4959's scratchpad):

| Snapshot | `variants_in_region` | `resolver.lookup_loci` |
|---|---|---|
| `.duckdb`, no `ensembl_variations` table | `EnsemblReferenceError` | `EnsemblReferenceError` |
| `.duckdb`, table `(chrom, pos)` | `BinderException` (`ref`) | `BinderException` (`id`) |
| `.duckdb`, table lacks `ref` only | `BinderException` (`ref`) | `BinderException` (`ref`) |
| parquet directory, `(chrom, pos)` | `BinderException` (`ref`) | `BinderException` (`id`) |

The reporter scoped it to a `.duckdb` core; the parquet directory is the real cache's shape and leaks the same way. The
ClinVar lane shares the wrapper and has the same gap: a parquet directory `(chrom, pos)` makes `clinvar.lookup_loci`
raise `BinderException` (`rsid`) and `clinvar.lookup_clin_sig` raise `BinderException`. No other lane was probed.

**`enrich` today.** The Ensembl cache link (`enrich/orchestration.py`, the `_lookup_loci` call) catches
`EnsemblReferenceUnavailable` and degrades to could-not-ask; anything else is fatal when the run needed coordinates and
a warning for a pair check alone, its comment naming "a foreign schema" as the fatal case. That is a decision on
record, and the candidates differ on it.

**Candidates.**

1. **Recommended: check the columns at open and raise the lane's `*ReferenceError`** (not `*Unavailable`). Each
   lane's reader states the columns its queries select, once; `_open_reference` and `clinvar._connect` read the
   relation's columns (`DESCRIBE`) and raise `EnsemblReferenceError` / `ClinVarReferenceError` naming the reference,
   the missing columns and the remedy (`cache pull --only <lane>`), as the missing-table case already does. `enrich`'s
   verdict does not move: the typed error is not `Unavailable`, so the fatal arm still takes it. This is the reporter's
   preferred option 1.
2. **Translate `BinderException` inside `reading_snapshot` to the lane's `*Unavailable`.** Rejected: it turns a
   wrong-schema core from fatal into could-not-ask in `enrich`, against the decision above, and a `BinderException`
   from a defect in our own SQL would read as "re-pull the lane".
3. **Docs only (the reporter's option 2): say which DuckDB error a wrong schema raises.** Rejected: it writes the
   storage engine's exception into the contract, and a consumer still imports DuckDB to catch it.

**Cost of candidate 1.** Both `*ReferenceError`s subclass `FileNotFoundError`, so a handler catching `OSError` now
takes the wrong-schema case: walk them (`clinvar.py:389` catches `(duckdb.Error, OSError)`), and the handlers catching
`duckdb.Error` that relied on the leak (`lookup.py`'s hint catches both families, so it reports the same finding).
One `DESCRIBE` per open, which reads the footer of one file of a parquet view.

**Tests.** Each row of the table above, and the ClinVar pair, raise the lane's `*ReferenceError` naming the missing
columns, red on 57e1ad97; a test that every column a reader's SQL selects is in its lane's stated set, so the check
cannot fall behind a new query; `enrich` with a wrong-schema core still stops when it needs coordinates and still
warns for a pair check alone. `variants_in_region`'s docstring names both types.

**Built (2026-12-21, on the `main` branch).** The local readers use one `DESCRIBE` per open to
check the Ensembl table or parquet view and the ClinVar parquet view. A missing column raises
the lane’s base reference error with the path, a count, examples and the pull command. ClinVar
checks the columns each of its three queries needs, so a placement-only snapshot still works.
Tests bind the SQL against the declared columns and cover both the fatal and advisory paths in
`enrich`. The patch leaves read-failure translation, other DuckDB errors and remote answers alone. The handlers
catching `OSError` or `FileNotFoundError` now take a wrong-schema snapshot as they took a missing table, the cost
candidate 1 named: the deprecated `ensembl_cache` resolution warns and keeps its input, the PRS drafter withholds or
falls back, and `draft-panel` reports the refusal; `enrich`, both lookup hints, dbSNP history, the clinical checks,
assertions and placement keep their verdicts.

**Residuals** none.

## RM619 — scaffolding `model_terms.csv` or `score_references.csv` brings no `meta.csv`, and its stub is a claim row, so a filled scaffold still fails "has no outcome row in meta.csv"

**Severity** low · **Status** open — **a patch, decided** (S231, just-module-creator, 2026-12-21, found probing the HIrisPlex example on 0.12; a defect against `scaffold`'s own contract that a scaffold "is never invalid for a reason unrelated to the stubs", no schema or name added; built by the correspondence seat on `main`) · **Owner** compiler (`scaffold.COMPANION_KINDS`, `scaffold.companions_for`, `scaffold.scaffold_module`) · *related* RM114, RM542, `@placeholder-protects-decision`, `@registry-completeness`

**The defect.** `COMPANION_KINDS` held only `variants.csv` ↔ `studies.csv`, so `companions_for(["model_terms.csv"])`
and `companions_for(["score_references.csv"])` were `[]`, while `compiler/scoring.py` refuses a local model with no
`meta.csv` outcome row. A second half the report did not name: the `meta.csv` stub is a *claim* row (`conclusion` a
placeholder, `link` blank), so even an author who added `meta.csv` and filled its placeholders wrote a row that is no
outcome and met the same refusal. The suite knew: `test_every_kind_can_be_scaffolded_and_filled` hand-added `meta.csv`
beside both kinds, and its fill helper rewrites the meta row into an outcome, so the fact lived in a third place.

**Reproduced** at `main` 611cf8de (probe `s231/` in correspondence session b2b2c406's scratchpad): every `DRAFTABLE`
kind scaffolded alone and filled as the suite fills it. Two fail for a table they were not given:

| Kind alone | Errors after filling |
|---|---|
| `model_terms.csv` | `model_terms.csv model '1' has no outcome row in meta.csv.` |
| `score_references.csv` | `module has no recognized table…`; `score_references.csv model '1' has no outcome row in meta.csv and no pgs.csv row binds it.` |

The other failures are composition (`licensing.csv`, `meta.csv`, `model_organisms.csv`, `overrides.csv`, `sources.csv`:
no table a module consists of, S21/RM124), not a missing companion. Beside `pgs.csv`, with `pgs.model` set to bind the
model, both still fail, now for `catalog_score_terms.csv`, a table the enricher's PGS terms pass derives: a bound
model cannot be scaffolded to valid, and it takes no outcome row.

**The reporter's options.** (1) add the entries, with `score_references.csv`'s conditional half; (2) derive the
companions from `scoring`'s rule. Built: (1), widened, and (2)'s aim met by a test rather than by derivation, because
`scoring`'s rule is over cells (an outcome row's `link`, a `pgs.model` naming the model), and a companion map is over
file kinds: no derivation from the one gives the other. What can be derived is the check that they agree.

- `model_terms.csv` → `meta.csv`; `score_references.csv` → `model_terms.csv`, `meta.csv`. Both pull nothing when
  `pgs.csv` is requested beside them: binding is a cell the scaffold cannot see, `pgs.csv` is the author's own signal,
  and a bound model takes no outcome row (RM114's rule: invite no empty table).
- Beside a local model, the `meta.csv` stub is an outcome row: `members` and `link` placeholders, `conclusion` empty.
  `members` stays a whole-cell placeholder, since `reject_template_placeholders` matches whole cells only and a
  placeholder inside `model_terms[model=…]` would pass it.
- `test_no_kind_scaffolded_alone_fails_for_a_table_it_was_not_given` walks every `DRAFTABLE` kind, so a kind that
  needs a companion nobody listed fails there; the pin test only walks the mapping's own keys. The hand-added
  `meta.csv` in `test_every_kind_can_be_scaffolded_and_filled` is gone.

**Tests.** Eleven red on 611cf8de's `scaffold.py`, green with the fix: the mapping, the five `companions_for` cases
(with and without `pgs.csv`), both kinds scaffolded alone and filled, the outcome stub's cells, the claim stub kept
beside a bound model, and the walk over every kind.

## RM620 — no drafter reads a class (multinomial) model: `draft_model_terms` writes one additive score with an `identity` outcome, so a class model's intercepts, per-class coefficients and outcome rows are typed by hand

**Severity** low · **Status** open — **a minor, decided: the even minor after 0.12** (S232, just-module-creator, 2026-12-21, found probing the HIrisPlex example on 0.12; a new drafting mode is a new public surface, a feature, so the next feature minor; the consumer reported it outside its 0.12 integration and has a workaround, typing the rows by hand, so D24 does not pull it into 0.13. Sized by the pm 2026-12-21 (unattended): **candidate 1**, a class mode of `draft_model_terms`; candidate 2 refused by the standing rule on reducing entities (a second provider for the same output). The open questions, decided: both supplement shapes, wide (one coefficient column per non-reference class) and long (a class column), since the entry names real sources of each; the reference class and the sign convention are **required flags with no default** (`@placeholder-protects-decision`: a default would be silently right for one source); per allele counted or per genotype stays the author's statement, as in the drafter's additive mode, never inferred; RM611's append report covers the per-class rows, so it builds after RM611 and RM615) · **Owner** enricher (`prs_supplement_draft`) · *related* RM542, RM611, RM615, `@drafting-scaffold`, `@placeholder-protects-decision`

**The gap.** 0.12 made `multinomial_logit` a link (`scoring.VALID_LINKS`), and `reference_examples/hirisplex` carries
three such models: one `meta.csv` outcome row per class (the reference class with `versus` empty, every other class
naming it in `versus`), and per non-reference class a `covariate=constant` intercept row and one coefficient row per
counted allele in `model_terms.csv`. The only model drafter, `prs_supplement_draft.draft_model_terms`, reads one
coefficient column into terms with an empty `phenotype` and writes one outcome row with `link` fixed to `identity`
(`_outcome`). Nothing in `just_dna_enricher/*_draft.py` drafts per-class coefficients or class outcome rows, so a
class model is typed by hand from the paper's table, the error-prone half: the class labels, which class is the
reference, and a coefficient's sign against it. Checked on `main` 611cf8de; the docs said nothing either way until
S232's documentation half (the drafter's section in ENRICHER.md and the supplement route in ENRICHING.md now say a
class model has no drafter).

**Candidates.**

1. **A class mode of `draft_model_terms`**: one coefficient column per non-reference class
   (`--class-column CLASS=HEADER`, repeated), the reference class named (`--reference-class`, required), intercepts
   from a row the author names; writes one outcome row per class with `link=multinomial_logit` and `versus`, and the
   per-class terms. It reuses the drafter's strand and locus machinery, which is the hard part.
2. **A provider of its own** beside `prs_supplement`. Same output, a second entry in `DRAFT_PROVIDERS`; it duplicates
   the locus machinery or factors it out first (DRAFTING_MATURITY's first missing thing, a common result protocol).

**Open questions for the design.** The supplement's shape varies: HIrisPlex's is a sheet with one column per class
and the intercepts as a row, others publish long tables (class, variant, beta). Whether a coefficient is "per allele
counted" or "per genotype" in a given paper is the author's to state, never inferred. Under RM611 the append report
must cover per-class rows. A sign convention (coefficient of the class against the reference, or the reverse) is a
property of the paper and needs a stated flag, never a default that is silently right for one source.

## RM621 — `conclusion_names_other_genotype` reads a genotype named as a comparison group ("compared with people who carry C/C") as text copied from that row: 24 of 24 false on a real module

**Severity** low · **Status** open — **a patch, decided** (S234, just-module-creator for a module repository's seat, 2026-12-21; it only narrows a warning, measured to lose no real finding; no code added to `VALID_WARNING_CODES`, the text unchanged; built by the correspondence seat on `main`) · **Owner** compiler (`conclusion._named_genotypes`) · *related* RM279, RM308, RM474, `@warning-text-is-api`

**The defect.** The rule (RM279) reports a register that names genotypes at its locus and never its own.
A sentence naming the *baseline* a row's figure is measured against, *"Here you are compared with people who carry
C/C; …"*, names another genotype by design, so 24 rows of one module that carry it deliberately all fired, and an
author trusting the warning would delete the most careful sentence the module has. Reproduced at `main` 2a0ce6c6 on
the reporter's smallest case (`rs4988235`, the `A/G` row naming `G/G`).

**Built: a fifth exclusion, per token.** A genotype that comparison language (`compared with`/`to`, `relative to`,
`versus`, `vs`, `than`) introduces earlier in its clause, within 64 characters (`_BASELINE_LOOKBACK`; the 24 of
`_LOOKBACK` do not reach "compared with people who carry "), is never an *other* genotype. It still counts as the row
naming **itself**: the first build dropped such tokens outright, and longevitymap `rs1800795`'s `C/C` row (*"rather
than in CC homozygotes"*) then fired for the `GC` it also names, a finding nothing raised before. A copied sentence
that also names a baseline still fires, listing only the copied genotype. `against` is left out: *"protects
against"* introduces no comparison group.

**Measured** over 874,939 rows (the 13 `reference_examples` tables and the nine v1 ports under
`just-dna-lite/data/interim/v1_port_0_5`; the registry modules of RM279's 653,706 were not on this machine): the same
10 findings before and after, RM279's ten real ones. Probes `s234/` in correspondence session b2b2c406's scratchpad.

**Rejected.** The reporter's option 2 (skip the locus's most common or reference genotype) needs a frequency or `ref`
the check does not have, and a copied sibling text naming the reference genotype would go quiet. Option 3 (a per-row
opt-out recorded in the row) is a new column, minor-class, for a case the exclusion now covers.

**Tests.** The reporter's sentence quiet and the copied-plus-baseline sentence naming only the copy, both red on
2a0ce6c6; the longevitymap row quiet, which guards against the first build.

## RM622 — `draft-model-terms` decodes a workbook supplement as UTF-8 text, so an `.xlsx` fails in the decoder ("can't decode byte 0xa6") instead of saying what the drafter reads

**Severity** low · **Status** open — **a patch, decided** (S233, just-module-creator's tester, 2026-12-21; a specific refusal on a path that already fails, `@specific-rejection`; no name added; built by the correspondence seat on `main`) · **Owner** enricher (`prs_supplement_draft.draft_model_terms`) · *related* RM542, RM611, RM620, `@specific-rejection`

**The defect.** `_read` opens any path not ending `.gz` as `utf-8-sig` text and sniffs the first line, so a workbook
fails in the decoder (`DraftError: could not read supplement …: 'utf-8' codec can't decode byte 0xa6 …`) before the
drafter's own "tab- or comma-delimited" message can speak. Neither `draft_model_terms`' docstring nor the CLI help
named a format beyond "TSV or CSV". The reporter's tester fetched 12 supplement files across three papers today
(Springer, Nature, BMC, Elsevier): all 12 workbooks.

**Built: the reporter's (a) and (b) both.** Before decoding, the file's first eight bytes (decompressed for `.gz`)
are compared with the ZIP signature (`.xlsx`, `.ods`) and the OLE2 signature (`.xls`); a match raises a `DraftError`
naming the container and `_SUPPLEMENT_FORMAT` ("a UTF-8 tab- or comma-delimited text table, optionally gzipped"), and
asks for the sheet to be exported. The bytes decide, never the suffix: a workbook saved as `.tsv` is still refused, and
a text table whose first cell starts `PK` still drafts. The docstring, the CLI help and ENRICHER.md's drafter section
say what is read. Reading a sheet ourselves is not built: the reporter did not ask, and it adds a dependency.

**Tests.** A workbook of each container, under five suffixes (`.xlsx`, `.ods`, `.xls`, `.tsv`, `.csv.gz`), is refused
naming its container and the format, without the decoder's words, writing nothing: 15 red on c0777e9d. A text table
whose header starts `PK` still drafts (a guard, green on both).

## RM623 — offline `lookup_variant` discards the bundle's local FASTA, so a dbSNP-history indel it could anchor reads "needs a reference anchor"

**Severity** low · **Status** open — **a patch, decided** (S235, just-dna-registry's correspondence seat, 2026-12-21, found reading the code for its 0.39 integration ledger; candidate 2 adds no name and follows the pattern two passes already use; built by the correspondence seat on `main` at the lead's word, for 0.12.3) · **Owner** enricher (`lookup._check_rsid_currency`) · *related* RM504, RM523, RM525, RM528, RM529

**The defect.** `lookup.py` (`_check_rsid_currency`, lines 651-653 at `main` f6b4373c, from RM528/RM529's 3232b268):
`sequences = None if offline else getattr(clients.ensembl, "sequences", None)`, then `SequenceProxy(offline=offline)`
when `None`. Under `offline` the bundle's source is never read, and the fresh offline proxy with the default seqrepo
URI answers nothing (`sequences.py`, `proxy()` returns `None` when `offline and not local_fasta`). So a dbSNP-history
replacement whose alleles are an indel gets `loci=None` and the hint says "`{rsid}`: dbSNP indel needs a reference
anchor", even when the bundle's resolver carries a `fasta+file` proxy that could anchor it offline. Confirmed by
reading; the reporter's reproduction is not yet run here.

**Candidates.**

1. **A `sequences=` parameter on `lookup_variant`**, meaning what it means on `enrich()` (RM523's shape). A new public
   parameter: minor.
2. **Recommended: keep the bundle's source through `sequences.held_by_one_run(…, offline=offline)`**, as
   `assertions.py:193` and `pgx_draft.py:126` already do: an online FASTA proxy becomes `SequenceProxy(uri=<its fasta
   uri>, offline=True)`, anything else the offline default. Offline stays network-free; online is unchanged. A patch.

**Tests.** Offline, a bundle carrying a `fasta+file` proxy anchors a history indel (red today); with no bundle, or
a seqrepo proxy, the "needs a reference anchor" finding stands; online unchanged.

## RM624 — every row a source-folding drafter writes is `needs_upgrade` the moment it is drafted: the fold states a direction through `state`, and the 0.3 axes it implies are left blank

**Severity** low · **Status** open — **a minor, decided: 0.13, candidate 2** (sized by the pm 2026-12-21: a defect just-dna-registry met integrating 0.12, so it joins 0.13 under D24 and holds its cut; candidate 2 because Stage 3's "no tool fills `direction`" already has its exception in the CIViC drafter, which writes the evidence direction CIViC states, and the FAQ's refusal is about `significant` refined by a weight sign, which no folding drafter writes; Stage 3 and the three drafters' "will not fill" lists are reworded in the same build; it moves `content_signature` for new drafts only, named in INTEGRATION_0_13) · proposed by S237 (just-dna-registry's correspondence, 2026-12-21, from its 0.39 sweep; the seat's reading of the semantics is answered in S237: the derived values are intended, `upgraded()` is right as it is; what remains is whether a fresh draft should be born drifted, which changes a drafter's output or the drift flag's meaning, so the pm sizes it) · **Owner** enricher (`clinvar_draft._row_cells`, `mitomap_draft`, `pubmind_draft`, `clin_sig.STATE_BY_CLIN_SIG`), format (`VariantRow.needs_upgrade`) · *related* `@axes-passthrough`, FAQ "Should the compiler fill a blank `direction` from `state`?", MODULE_LIFECYCLE § Stage 3

**What happens.** Three drafters fold a definite clinical call into the required `state` through the shared
`STATE_BY_CLIN_SIG` (`pathogenic`/`likely_pathogenic` → `risk`, `benign`/`likely_benign` → `neutral`) and leave
`direction` and `stat_significance` blank, as MODULE_LIFECYCLE § Stage 3 says no tool fills `direction`. The format reads
`state` in the trimmed set as the legacy spelling of a direction: `effective_direction` already answers `risk` on the
drafted row, and `upgraded()` materializes it, with `stat_significance=unknown` beside it. So `needs_upgrade` is true
on every such row the moment it is written, and the marketplace's drift flow cannot tell a fresh draft from a 0.2-era
module. A registry that drafts, publishes, then sweeps publishes the same claim twice under two `content_signature`s.

**Reproduced** at `main` 85842196, no network (probes `s237/probe.py`, `s237/probe_compile.py` in correspondence session
366aae65's scratchpad): a drafter-shaped row with `clin_sig=pathogenic, state=risk` upgrades `direction` None → `risk`,
`stat_significance` None → `unknown`; with `likely_benign, state=neutral`, to `neutral`/`unknown`; both idempotent.
Through the real path on `reference_examples/pathogenic_clinvar` (328 rows, `state=risk`, no `direction` column): 328
of 328 `needs_upgrade`; compiled as authored, `weights.parquet` `direction` and `stat_significance` all null; upgraded
and recompiled, all `risk`/`unknown`, and `content_signature` moves (`239c81da…` → `ea963467…`).

**Why the semantics are not the question.** The drafter's own words make `state=risk` a direction claim: it writes
`state` only for a definite call, and stubs it otherwise because "`risk` would assert a direction the submitters did
not" (`_state_stub_warnings`). The derivation adds nothing for these rows (`_STATE_TO_DIRECTION` maps `risk` and
`neutral` to themselves; the FAQ's "fabricated fact" is `significant` refined by the weight sign, which no drafter
writes). P8 keeps `state` required, so a drafted row cannot carry "no direction stated" except as a stub.

**Candidates.**

1. **Docs only.** Say in the three drafters' "will not fill" lists, Stage 3 and COMPILER § Upgrade derivation that the
   fold states the direction through `state`, that `direction` stays blank because Stage 3 keeps it the author's cell,
   and that a fresh draft is therefore `needs_upgrade`. Drawback: the noise stays; every drafted module costs a second
   version at its first sweep.
2. **Recommended: the drafters write the 0.3 axes their fold implies** (`direction` from the same map, through
   `derive.direction_from_state`, and `stat_significance=unknown`), so a draft is born upgraded. Drawback: Stage 3's
   "no tool fills `direction`" line is reworded to "except the direction a definite call's `state` fold already
   states", one more cell a check could later compare; drafts written after the change differ in `content_signature`
   from today's for the same records (existing modules are untouched: drafting appends).
3. **`needs_upgrade` ignores a lossless materialization** (blank `direction`/`stat_significance` where `state` is in the
   trimmed set). Drawback: it changes the marketplace contract's flag, and a module never upgraded keeps a null
   `direction` in its parquet, which a parquet-side reader cannot derive without Python (COMPILER § "The parquet
   column is the authored value").

**Tests.** For each of the three drafters and each folded call, a drafted row is not `needs_upgrade` (candidate 2) or
is, with the reason documented (candidate 1); the compile of a drafted module carries the folded `direction` in
`weights.parquet` (candidate 2); P7: `upgraded()` of a born-upgraded row is the row itself.

**Built (2026-12-22, on the `0.13` branch).** Candidate 2 writes both axes through `clin_sig._state_cells`
in all three drafters. An unmapped call leaves both blank. Once the required stubs are filled, the
four folded calls are fixed points for ClinVar and MITOMAP. PubMind still leaves the ClinVar flags
empty, so `upgraded()` adds one. The draft digest still covers the checked call alone beside identity.
The compiler, upgrade rules, existing modules and reference drafts are unchanged. A fresh ClinVar
draft preserves both signatures through reverse and recompile. A re-draft over an older header
reports `already_present` and leaves the file intact.

**Built (2026-12-23, on the `0.13` branch).** Review round 1 found the same gap in CIViC.
Its drafter now writes `stat_significance=unknown` for both `risk` and `protective`, leaving
`clin_sig` blank. A test walks the `variants.csv` providers in `DRAFT_PROVIDERS`, fills the
remaining stubs on rows with a drafted state and checks that `upgraded()` returns an equal row.
Existing rows, the upgrade rules and the author's choice where `state` is stubbed are unchanged.

**Residuals** RM640 (PubMind's flags) and RM641 (MITOMAP's flags), both built in 0.13. CIViC's
`stat_significance=unknown` is in ENRICHER.md's `civic_draft` row.

## RM625 — the CPIC drafter writes only star, `Reference` and HGVS names, so a gene named otherwise (G6PD, CFTR) drafts nothing, and the skip says "legacy or alias names" of names that are neither

**Severity** low · **Status** open — **a minor, decided: the even minor after 0.12 (0.14), candidate 1** (sized by the pm 2026-12-21: new drafter behaviour, not a defect of 0.12, so a feature minor's; candidate 3's aggregation and true skip reason ship with it; the whitespace spelling goes to 0.14's interview, desk #909, the pm's default dropping the space as RM253 does for HGVS, with `B (reference)` → `B(reference)`) · proposed by S238 (just-module-creator, 2026-12-21, its `F301`; new drafter behaviour and a naming policy, no model, column or pattern touched, so legal in any release; the pm sizes, and the spelling of whitespace names is a naming call like RM253's) · **Owner** enricher (`cpic_notation.draft_name`, `pgx_draft._haplotype_rows`, `pgx_draft.draft_gene`) · *related* RM253, RM269, RM5, RM334, RM595

**What happens.** `draft_name` returns a name only for a star allele, CPIC's `Reference`, or an all-HGVS name (RM253);
everything else is skipped with "is not a star-allele string or an HGVS-named allele this drafter can write", once per
allele and once more per defining row, unaggregated (567 lines for G6PD), and the diplotype bucket calls them "legacy or
alias names". Nothing in the format refuses most of them: `HAPLOTYPE_NAME_PATTERN` is `^\S+$`. RM253 decided the HGVS
spelling and kept G6PD's comma *alias lists* out ("an `&` there would claim a compound"); plain names were never
decided, only not reached. No DECISIONS entry covers them.

**Reproduced** at `main` 89c313e0, offline, snapshot `cpic_snapshot_b0ffd4c6f010` (built 2026-09-02): `draft --gene G6PD`
adds 0 rows. Over the whole snapshot, names `draft_name` refuses that fit the pattern, by gene: G6PD 138 (49 with
whitespace), CFTR 103 (1), HLA-B 3, HLA-A 1, CYP2D6 3 (`*1x≥3`, `*2x≥3`, `*4x≥3`); ABCG2, IFNL3, VKORC1 only whitespace
names (`rs2231142 reference (G)`). Of the pattern-fitting ones, CFTR's `F508C,S1251N` carries a comma; no space-dropped
spelling collides with another name of its gene. Probes `s238_probe.py`, `s238_probe2.py`, `s238_probe3.py` in
correspondence session 366aae65's scratchpad.

**Why "whatever the pattern accepts" is not the rule.** The pattern admits CYP2D6's copy-number names (RM5's
structural alleles, no defining event), HLA's `*57:01` (refused by the model, RM334, with its own message), and a
name carrying `,` `;` `|` `/` or `&`, each of which already means something in a drafted cell.

**Candidates.**

1. **Recommended: write a CPIC name verbatim when it fits the pattern and carries no separator (`/ , ; | &`) and no
   copy-number notation (`≥`).** HLA names then reach `hla_allele_refusal` and are skipped with the model's reason.
   Measured with `draft_name` rebound this way: G6PD drafts 138 `allele_function.csv`, 142 `haplotypes.csv` and **9,591
   `diplotypes.csv`** rows (pairs of two plain names, not only the 187 singles RM269 keeps out), and compiles `--strict`;
   its warnings are 9 alleles whose `DEL` notation needs the reference (offline) and one phase-ambiguous group. CFTR
   gains up to 102 names (not drafted in the probe). `draft_name` stays a fixed point, so `pgx`'s function check keys
   the same. Drawback: a drafted G6PD module has no reference allele, because `B (reference)` has a space; and CFTR's
   legacy names enter modules with no decision on whether they are the names a CFTR author wants.
2. **A gene allowlist (G6PD only).** Drawback: a hand-kept list, and CFTR stays skipped for no stated reason.
3. **Words only.** Aggregate the per-allele skip by reason and say the true one (a name that is not star, `Reference`
   or HGVS; a separator; copy number; whitespace). Drawback: G6PD still drafts nothing. Its aggregation half belongs in
   1 and 2 too.

**Open, for the naming call.** How a whitespace name is spelled: dropping the space (as RM253 does for HGVS) gives
`A-202A_376G`, `B(reference)`, `BangkokNoi`, `rs2231142reference(G)`; the comma alias lists stay out under RM253's
reason. The reporter's ask 3.

**Tests.** Over the snapshot, the set of names written equals the set the rule admits, per gene, with each refusal
bucketed; `draft_name` stays a fixed point over every name it writes; a G6PD draft compiles `--strict`; CYP2D6's
copy-number names and HLA's colon names stay skipped with their own reasons.

## RM626 — the supplement drafter refuses a coefficient printed with its interval in one cell (`-0.12 (-0.14, -0.097)`) or with a typeset minus sign (U+2212), so a supplement printed for a reader drafts nothing

**Severity** medium · **Status** open — **a patch and a minor, decided** (sized by the pm 2026-12-22): the U+2212 fold a patch on `main`, version by omission; the minor half, candidate 1, the even minor after 0.12 (0.14), spelled `--packed FIELD` (repeatable; the Python API takes the same field names), a new surface a feature minor carries · proposed by S239 (just-module-creator, 2026-12-21, its RM167; reproduced the same day) · **Owner** enricher (`prs_supplement_draft._parse`, `draft_model_terms`, the `draft --supplement` command) · *related* RM615, RM618, `@non-nucleotide-spelling`, `@specific-rejection`, `@a-withhold-cannot-be-delegated-to-a-default-that-is-a-definite-answer`

**What happens.** `_parse` hands each numeric cell to `ModelTermRow` as the supplement spells it. A cell printed with
its interval, `-0.12 (-0.14, -0.097)`, and a cell whose minus is U+2212, `−0.12`, both fail `float_parsing` and are
refused `invalid coefficient`. Bell 2021 (PMID 33536631, Supplementary Data 2) prints every effect the first way: 86
rows read, 84 refused, no term.

**Reproduced** at `main` 189866b8 on `_read` with a three-row TSV: `-0.12` drafts; `−0.12` and
`-0.12 (-0.14, -0.097)` are refused `invalid coefficient`. Probe `s239_240/probe.py` in correspondence session
f2af2639's scratchpad.

**The patch half: fold U+2212 to `-` in every cell the drafter reads as a number** (`coefficient`, `frequency`,
`start`) before the model sees it. It is the same character typeset, so nothing is guessed. Only U+2212: an en dash
is also a range separator, and a leading one is left refused. No new name, no field, no CLI change. The authored
`model_terms.csv` stays as strict as it is: the drafter writes the float it read, so the fold never reaches a module.

**The minor half: read a packed cell under a stated grammar, only when asked.**

1. **Recommended: an explicit option naming the column as packed** (the reporter's shape 1; spelling for the pm, e.g.
   `--packed coefficient`). The cell must be an estimate followed by one bracketed interval, the bounds separated by
   `,` `;` `to` or a dash, optionally labelled `95% CI`, and `lower ≤ estimate ≤ upper` must hold. Anything else is
   refused by name ("not an estimate with its interval"), so `0.12 ± 0.01` and `0.12 (0.003)` (an estimate and its
   SE) are never read as an estimate. A plain number in a packed column is read as itself. The interval is checked and
   then dropped, because `ModelTermRow` has no column for it; the result line counts the cells read this way.
2. **Parse every coefficient leniently.** Refused: a bracket holding an SE reads the same as one holding an
   interval, and the drafter cannot know which it was given (the reporter's own argument). That is the
   withhold-on-unknown rule.
3. **Nothing upstream: the consumer keeps splitting the column** (module-creator's `save_estimate_column` does this
   today). Drawback: every author outside that tool edits the sheet by hand, and the grammar lives in one consumer.

**Not filed: keeping the interval.** A `coefficient_lower` / `coefficient_upper` pair on `ModelTermRow` would be an
authored-schema change at full cost. Nobody has asked for it; option 1 neither needs it nor blocks it.

**Tests.** `−0.12` drafts as `-0.12` in each numeric field, and a leading en dash stays refused. Under option 1, a
packed column reads every spelling in the grammar to the same float; `0.12 ± 0.01`, `0.12 (0.003)` and an estimate
outside its interval are each refused by name; without the option, a packed cell is refused as today.

**Built (2026-12-22, on the `main` branch).** The patch half folds U+2212 to `-` in `coefficient`,
`frequency` and `start` before `ModelTermRow` validates them. A negative coefficient drafts, while
a negative effect-allele frequency or position still fails its bound. The minor half stays open for
0.14. A leading en dash and a packed interval still give `invalid coefficient`.

**Residuals** none to file: the minor half, `--packed FIELD` in the CLI and the Python API, stays open in this entry for 0.14.

## RM627 — `draft --supplement --column` can rebind a field but cannot leave one unread, so a header matching an alias (`Position` on another build) is always read

**Severity** low · **Status** open — **a patch, decided: candidate 1** (sized by the pm 2026-12-22: an empty `--column FIELD=` turns a refusal into a meaning, and no name, option or signature moves, so it is patch-sized and goes into the next patch on `main` by omission; the build measures the half locus noted below) · proposed as a minor (a new meaning of the `--column` option, a CLI surface) (S240, just-module-creator, 2026-12-21, its F303; reproduced the same day) · **Owner** enricher (`prs_supplement_draft._columns`) · *related* RM239, `@specific-rejection`, `@published-identity-not-liftover`, `@old-assembly-vs-shift`

**What happens.** A field the author does not name with `--column` is matched by `_ALIASES`, so a header `Position`
binds `start` by itself. The override parser refuses an empty value (`not value.strip()`), and naming a header that is
not there is refused as `missing start header`. So there is no way to say "read no start". A sheet whose coordinates
are on another build (Cho 2024, PMID 38658550, Supplementary Data 3: 270 GRCh37 lead loci in a GRCh38 module) then
stubs 267 rows `prs_supplement_locus_mismatch`, when drafting by rsID and letting resolution place each term is the
repair `@published-identity-not-liftover` names. The author has to delete the columns from the file first.

**Reproduced** at `main` 189866b8 on `_columns` with Cho's headers: by default `start` binds `Position`;
`--column start=` is refused `expected one --column FIELD=HEADER per field`, and `--column start=nonexistent` is
refused `missing start header`. Probes `s239_240/probe.py`, `probe2.py` in correspondence session f2af2639's
scratchpad.

**Seen beside it, not probed further.** `ModelTermRow` accepts an rsID with `start` and no `chrom`, and `Chromosome`
matches no `chrom` alias, so on Cho's headers with no `--column` the drafter reads the GRCh37 `start` alone and
`_draft_rows` writes it into the term. What the compile then does with that half locus is not measured here; the
build that settles this item should check it, since unbinding `start` is exactly the author's way out of it.

**Candidates.**

1. **Recommended: `--column FIELD=` (an empty header) means the field is not read, by alias either** (the reporter's
   smallest shape). Still refused: an unknown field, a field given twice, and the two required fields
   (`effect_allele`, `coefficient`), with a message saying they are required. The result says which fields were left
   unread, beside `columns dropped`. The Python API keeps its `column` sequence, so no signature moves.
2. **`--ignore HEADER`.** Drawback: it names a header, not a field, so it needs a rule for a header an explicit
   `--column` also names, and a second option for one concern.

**Tests.** With `start=` given, a `Position` header binds nothing and appears among the dropped columns; `chrom=`
and `start=` together draft Cho-shaped rows by rsID alone; `effect_allele=` and `coefficient=` are refused as
required; `start=` given twice is refused; the default binding without the option is unchanged.

**Built (2026-12-22, on the `main` branch).** `draft-model-terms --column FIELD=` skips an optional
field even when aliases match. Whitespace alone also skips it. The report names these fields beside
the dropped headers. No option, signature or public result field changed. With Cho’s headers and no
override, the drafter still writes the rsID and `Position` as `start` with an empty `chrom`. Strict
validation and compilation accept the row. A matching placement fills `chrom` in the artifact. Without
resolution or with a conflicting start the row joins only by rsID, with a warning. A conflict also
raises `positional_identity_contradicted`. Reverse restores the half coordinate in all three cases.
The compiler was unchanged.

**Residuals** RM632 (`positional_rows_unjoinable` blames multiple placements or an allele conflict even when the sole
placement hosts the allele and only the authored `start` disagrees).

## RM628 — a consumer cannot read which release the Hub publishes for a pulled lane, and `verify_lane`'s "another release" is told from other `cannot_say` answers only by its wording

**Severity** low · **Status** open — **a minor, decided: the even minor after 0.12 (0.14), candidate 1** (sized by the pm 2026-12-22: a new public name and a new closed field are a feature minor's; not a 0.12 integration defect, so 0.13 is not held for it; built on RM612's public `verify_lanes` from 0.13; the same-label rewrite is decided at the build, the pm's default its own `cause` member) · proposed (a new public function and a new field on `CacheFileVerification`) (S241, just-module-creator, 2026-12-22, its F304; reproduced the same day) · **Owner** enricher (`download._published_release_label`, `download._release_listing`, `download.CacheFileVerification`) · *related* RM612, RM420, RM541, RM378, `@warning-code-names-the-finding`, `@client-exception-contract`, `@unreachable-not-absent`

**What happens.** Two gaps around one question, "is the lane I hold the release the Hub publishes?".

1. Every reader of the published release label is private: `_published_release_label(fs, repo_root, release_label)`
   and `_compare_with_hub`, which fill a `_FollowHub` that only `cache pull` and `cache prepare` construct
   (`_FollowHub`'s docstring: "Private on `main`, because a new public name is minor scope"). A consumer planning
   before it spends a pull has no call that answers it, so just-module-creator's `provision_caches` dry run says
   "held" where it should say "held, the Hub publishes `clinvar_2026-12-08`".
2. `verify_lane` answers `cannot_say` with the reason `"The hub publishes another release than the one on disk."`
   for every file of such a lane (26 of 26 on the reporter's `clinvar_2026-11-29`). `CacheFileVerification` has
   `path`, `answer`, `reason`, `reference`; `reference` is `None` there, so nothing on the row names the published
   release, and the only handle separating "re-pull" from "no pull record" (pull), "the hub could not be asked"
   (retry) or "no digest" / "malformed digest" (nothing to compare) is the sentence. Our own
   `test_unknown_reasons_are_distinct_and_repair_leaves_the_file_alone` tells its five reasons apart the same way,
   by `fragment in row.reason`.

**Reproduced** at `main` 331412e1 with `test_cache_verify`'s stand-in hub: a clinvar lane pulled at `v1`, the hub's
`release.json` then moved to `v2`; `verify_lane` returns `CacheFileVerification(path='data/clinvar-chr1.parquet',
answer='cannot_say', reason='The hub publishes another release than the one on disk.', reference=None)`, and
`download` exports no public name for the published label. Probe `s241/test_probe.py` in correspondence session
34701ffe's scratchpad.

**Seen beside it, an open question for the build.** `_release_listing` says "another release" when the listed
`release.json` digest differs from the one the pull record pins, not when the label differs: the test above triggers
it by appending a newline to an unchanged `v1`. So a field carrying the published label may equal the local one. The
build decides whether a same-label rewrite is the same cause, or its own (the description moved, the release did not).

**Candidates.**

1. **Recommended: both halves, typed.** (a) A public `published_release(lane) -> str | None` beside `verify_lane`,
   `_published_release_label` behind it unchanged: `None` when the Hub states no release, could-not-ask raised as a
   type of the lane's (`@client-exception-contract`), never `None` (`@unreachable-not-absent`). (b) A closed `cause`
   on `CacheFileVerification`, one member per remediation (`@warning-code-names-the-finding`), and a `published`
   field holding the Hub's label on the "another release" rows. The reason text stays for people.
2. **Module constants for the reason strings.** Drawback: several reasons embed an exception's text ("The hub could
   not be asked (…)", "The file could not be read (…)"), so a constant matches only the fixed ones, and a consumer
   still compares prose by equality.
3. **(a) alone, the reporter's first ask.** Drawback: `verify` keeps answering in prose, and a consumer that verified
   still asks the Hub a second time for the label.

**Tests.** `published_release` on a stand-in hub: the label, `None` for a repo stating none, a raise when the hub is
down. Every `cannot_say` arm of `verify_lane` yields a distinct `cause`, the set equal to the vocabulary (walked, not
counted); the "another release" rows carry the published label; the existing distinct-reasons test asserts causes
instead of fragments.

## RM629 — the published enricher breaks on duckdb 2: every folded-key lookup is refused, and two damaged-file fallbacks crash

**Severity** high · **Status** open — **a patch, decided, built** (the correspondence seat's duckdb 2 lock trial, 2026-12-22; the lambda half built by that seat, 5a4f4259, halves 2–4 by the lead, both on `main` for 0.12.3) · **Owner** enricher (`key_compare`, `parquet_reads.is_parquet_read_failure`, `resolver` RM344's open handler) · *related* RM344, RM343, RM430, RM454, `@hash-the-probe`, `@client-exception-contract`

**What happens.** `just-dna-enricher` 0.12.1 declares `duckdb>=1.1.0` with no ceiling, so an install that is not
locked, or a consumer's next `uv lock --upgrade` without a cap, takes duckdb 2.0.1 (on PyPI since 2026-11-20). On it:

1. **Every folded or multi-member key compare is refused.** `key_compare.py:99` and `:149` build
   `list_transform(..., member -> ...)` and `list_transform(..., ch -> ...)`; duckdb 2.0.1 raises
   `BinderException: Deprecated lambda arrow (->) detected`. 191 of the suite's failures, across the remote keyed
   lanes, drug labels, constraint, ClinVar drafting, PubMind, CPIC notation, the panel and the fact passes. The new
   spelling `lambda x: ...` reads on 1.3.0 and later; 1.1.3 and 1.2.2 refuse it (`ParserException`, measured on
   Python 3.12 wheels), so the fix raises the floor to `duckdb>=1.3.0`. Every consumer locks 1.5.6 today.
2. **A damaged parquet is no longer recognised as one.** 2.0.1 raises an untyped `duckdb.Error` "Footer length
   error in file '…'", which `parquet_reads.is_parquet_read_failure` (`parquet_reads.py:12`) does not list, so
   `resolver._rsid_rows` (`resolver.py:1082`) and every `reading_snapshot` lane re-raise it instead of falling back
   (`test_ensembl_rsid_index.py::test_an_index_that_cannot_be_read_is_no_answer_and_the_core_is_scanned[True]`).
3. **RM344's fallback misses a damaged `.duckdb`.** `resolver.py:159` catches `duckdb.IOException`; 2.0.1 reports a
   bad header checksum as an untyped `duckdb.Error` "Corrupt database file: computed checksum …", so the open crashes
   where 1.x fell back to the parquet. The fixture `test_resolver_unreadable_db.py:29` asserts `IOException` and
   errors at setup (5 tests). RM344's own case, a file a newer duckdb wrote, still raises `IOException` on 1.5.6.
4. **Two tests only.** `test_corrupt_loci_snapshot.py:256` passes `COPY (… read_parquet(?)) TO ?` its parameters
   destination first, which 1.x bound and 2.0 binds in textual order (no production `COPY … TO ?`, grepped over
   `enricher/src`, `compiler/src`, `scripts`); `test_snapshot_columns.py:238` reuses a connection with a result still
   open, which 2.0's streaming results refuse (`ResourceInUseException`).

**Measured** on branch `correspondence/duckdb-2` (the lock moved to 2.0.1 alone, `uv lock --upgrade-package duckdb`,
from `origin/main` 27a78ae6): the full suite 210 failed, 11001 passed, 157 skipped, 5 errors; with the two lambdas
respelled, 9 remain, the four causes above. ruff, `ruff format --check`, the key type gate, CI's `httpfs` install and
the strict docs build pass on 2.0.1. The duckdb ledger's 2026-11-20 verdict ("2.0.1 passes `enricher/tests` whole")
predates both lambda sites, which came with 0.9 (0271891f, 2026-11-18, and 9a0f91a7, 2026-11-26, both on the 0.9
branch then).

**Repair.** Half 1 is mechanical: respell, raise the floor, a guard test refusing the arrow spelling in our SQL.
Halves 2 and 3 widen what counts as a read failure: 2.0's untyped messages, keyed so that a foreign schema still
passes through (`reading_snapshot`'s contract). Half 4 is the tests. Until 2 and 3 ship, an enricher that floors
1.3.0 without a `<2` ceiling still crashes on a damaged file under 2.0; whether the next enricher patch carries a
`duckdb<2` cap depends on whether it carries 2 and 3.

**Built: halves 2–4 (2026-12-22, on `main`).** `is_parquet_read_failure` takes 2.0's untyped "Footer length error in
file", and a new `is_database_open_failure` beside it takes either major's spelling of a bad block checksum
(`IOException` on 1.x, the bare "Corrupt database file:" on 2.0.1, both measured); RM344's open in
`resolver._select_reference` asks it and re-raises anything else. The two Hugging Face reads in `remote.py` caught
`IOException`/`InvalidInputException` only, the same class of miss the entry did not list, and now go through
`is_parquet_read_failure` too. A foreign schema is still a `BinderException` on both majors, so it still passes
through. The two tests no longer depend on the major (no `COPY … TO ?`, a `DESCRIBE` fetched before reuse), and
`test_duckdb_read_failures.py` holds both majors' spellings of each damage, since the suite runs one duckdb at a time.
The whole enricher suite passes on 2.0.1 (6259 passed, 144 skipped, half 1 applied) and on 1.5.6. With both halves
in, the next enricher patch needs no `duckdb<2` cap.

## RM630 — the AlphaGenome variant-impact check never looks up an rsID-only row: it files it `absent_from_snapshot`, under one shared label, and attests a `subjects` short of the module

**Severity** medium · **Status** open — **a patch and a minor, decided** (sized by the pm 2026-12-22): parts 1 and 3 a patch on `main`, version by omission; part 2, the `unplaced` reason, a new closed member, so 0.13's (a fix: a row nothing places is not absent, `@unreachable-not-absent`), with a line in INTEGRATION_0_13's old-reader table; not from a 0.12 integration, so it does not hold the cut beyond its own build · proposed (S242, just-module-creator, 2026-12-22, building its RM175 wrapper; reproduced the same day) · **Owner** enricher (`alphagenome_check._label`, `alphagenome_check.read_local_scores`, `alphagenome_check.check_variant_impact`) · *related* RM193, RM612, `@unreachable-not-absent`, `@vrs-coverage`, `@roster-is-as-wide-as-the-tables-it-reads`, `@snapshot-pipe-alt`

**What happens.** `check_variant_impact` reads only the coordinates a row authors.

1. `read_local_scores` skips a row without `chrom`/`start`/`ref`/`alts`
   (`enricher/src/just_dna_enricher/alphagenome_check.py:289`), and `check_variant_impact` then files every row it got
   no score for as `absent_from_snapshot` (`:473`). That reason's docstring (`:156`) says "the local artifact has no
   row", but nobody asked the artifact: the row's placement sits in `resolution.csv`, which the pass never reads.
2. A row that nothing places, authored or resolved, has no reason of its own. It is filed `absent_from_snapshot` too,
   which breaks the "four histories, four remedies" rule that docstring states.
3. `_label` (`:179`) carries no rsID, so every rsID-only row is labelled `None:None >`. `subjects` (`:167`) counts
   a set of labels, so those rows collapse into one subject, and `by_label` (`:489`) keeps only the last of them.

Reproduced at 40b02f63 on `reference_examples/hfe_hemochromatosis` (13 rows: 11 rsID-only over 10 rsIDs, since
`rs1800562` carries two genotypes, and 2 positional rows at `6:26091590` with ALTs `A` and `T`; `resolution.csv` places
the rsIDs on chr6). `check_variant_impact(spec, reference=..., write=False)` against a stand-in snapshot: 13 entries
in `unanswered`, all `absent_from_snapshot`, 11 of them labelled `None:None >`; `subjects` 3. The correct count is 12
(10 rsIDs plus 2 positional ALTs): `subjects` counts **variants**, not rows, which is why it counts a set (its
docstring). The reporter's ask for "rows" would bring back the over-count that docstring records.

**Candidates.**

1. **Read placement from `resolution.csv`** for a row with no authored coordinates, through `resolve_sidecar` and
   the overlay (`overlaid_input_rows`), as `identifiers._variant_chromosomes` (`identifiers.py:1705`) does for its
   chromosome. An injected table only; nothing is fetched. A patch: no new public name, and a row that was never
   asked is asked.
2. **A fifth reason, `unplaced`**, for a row with neither authored coordinates nor a usable placement. A new member
   of the reasons `unanswered` carries, so a minor (a consumer matching on reasons meets a string it has not seen).
   Until it ships, part 1 still files an unplaced row `absent_from_snapshot`, so the patch's CHANGELOG line says so.
3. **A label that keeps variants apart**: `rsid` when there are no authored coordinates, else today's spelling. Two
   genotype rows of one rsID stay one subject. A patch.

**Open at the build.** A placement that carries several ALTs (`@snapshot-pipe-alt`): today an authored row is looked
up at its first ALT only (`:288`); whether a resolved row is looked up at every ALT it places, or at the ALT its
genotype names, is decided with the tests.

**Docs.** ENRICHER.md's AlphaGenome section: what the pass reads (authored coordinates, then `resolution.csv`) and the
reasons. CHANGELOG under the release that carries each part.

**Built (2026-12-22, on the `main` branch).** Parts 1 and 3 for 0.12.3. The check labels an rsID-only
row by its rsID and reads its placements from the injected `resolution.csv` after applying the
overlay. The snapshot lookup and threshold refinement use the ALTs the genotype names across the
key's loci. HFE's `rs1256311452` names `T/T` at a `G,T` placement, so taking the first ALT would
score the wrong allele. Authored coordinates keep their first ALT. HFE counts as 12 variants.
Part 2 (`unplaced`) stays open for 0.13. Until then a row nothing places stays `absent_from_snapshot`.

**Built (2026-12-22, on the `0.13` branch).** Part 2 adds `unplaced` to the check's unanswered
reasons. An incomplete authored site can use a placement. If no lookup is possible, one warning
groups the rows by missing table, missing usable GRCh38 locus or genotype naming no placed ALT.
A row with neither an rsID nor a position fails validation before this check. A snapshot miss
still needs a lookup. Subject counting and the verification format stay unchanged.

**Residuals** none (the build's one, a stale "four histories" comment in `cli/alphagenome_commands.py`, was fixed by the lead in the same merge).

## RM631 — gnomAD now answers a multi-allelic rsID with a pathless "Multiple variants found", so `resolve_rsids` raises and the whole batch is lost instead of rerouted

**Severity** high · **Status** open — **a patch, decided, built** (S243, just-module-creator, 2026-12-22, building its RM176; reproduced live the same day; candidate 1, a defect against `resolve_rsids`' own docstring, built by the lead on `main` for 0.12.3) · **Owner** enricher (`gnomad._errors_by_alias`, `GnomadClient._post_batch`, `GnomadClient.resolve_rsids`) · *related* `@gnomad-rate-limits`, `@unreachable-not-absent`, `@answered-is-not-absent`

**What happens.** gnomAD's GraphQL API now reports "Multiple variants found, query using variant ID to select one."
with **no `path`**, beside a `null` node at the rsID's alias. `_errors_by_alias` (`enricher/src/just_dna_enricher/gnomad.py:219`)
files a pathless error as fatal unless its text is an absence (`_ABSENCE_MESSAGES`, `:211`), so `_post_batch` (`:422`)
raises `GnomadError` before `resolve_rsids` (`:443`) ever reads `_MULTIPLE_VARIANTS_RE`. The `variant_search` reroute
its docstring promises never runs, and every other rsID of the batch (up to `batch_size`, 20) is lost with it. Callers
see an outage: `model_frequencies` raises `FrequencyUnavailable("gnomAD could not place model terms: ...")`
(`frequencies.py:258`), and the resolver chain's gnomAD link fails whole. No workaround: a one-rsID call for `rs334`
raises too. The recorded fixture in `enricher/tests/test_gnomad.py` carries a `path`, which is what kept this green.

**Reproduced** at 35193d67, live (gnomAD r4, 2026-12-22 ~03:00 UTC), probes `s243/probe{,2,3}.py` in session
f161e7f0's scratchpad: `resolve_rsids(["rs334", "rs4988235"])` raises; `["rs4988235"]` alone resolves to
`2-135851076-G-A`. A seven-rsID batch (`rs121913529`, `rs334`, an rsID gnomAD lacks, `rs1799945`, `rs28934578`,
`rs121913530`, `rs63750447`) came back with four pathless errors in the order multiple, not found, multiple, multiple,
and `null` at v0, v1, v2, v4. `rs334` is v1, yet the second error is the absence, so **the errors are not in alias
order**. A `null` from an ambiguous rsID and a `null` from an absent one look the same. `variant_search` is unchanged:
`rs334` gives `11-5227002-T-A` and `11-5227002-T-G`, and an absent rsID gives `[]`.

**Candidates.**

1. **Reroute every unanswered `null` node of a batch that carries a pathless "Multiple variants found"** (recommended).
   `_post_batch` takes the messages a caller treats as per-subject when pathless (for `resolve_rsids` only,
   `_MULTIPLE_VARIANTS_RE`; the frequency and constraint passes keep raising on it), and hands back whether one came.
   `resolve_rsids` then sends every alias with a `null` node and no path error to `variant_search`. An absent rsID
   costs one place in a batched search and comes back empty, so it still falls through to "not found". A patch: no
   new public name, and the docstring's own promise is kept.
2. **Match the message as an absence**, as `_ABSENCE_MESSAGES` does (the reporter's second suggestion). Refused: the
   error never reaches `by_alias`, so `rs334` reads as absent and is never rerouted. That turns today's loud failure
   into a silent `not_found`, which is worse.
3. **Map the pathless errors to aliases by order** (the reporter's first suggestion). Refused: the probe above shows
   the errors out of alias order.
4. **Reroute every `null` node of every batch**, ambiguous or not. Simpler, but it costs one more paced request
   whenever a batch holds an absence, which is most batches, against a 10-requests-per-minute limit. Kept as the
   fallback if gnomAD stops sending the message at all.

**Tests.** A recorded pathless reply (the seven-rsID payload above) through `resolve_rsids`, asserting the multi-allelic
rsIDs are rerouted, the absent one is not in the result and not in `unanswered`, and the good ones are kept. Also a
frequency batch with the same pathless message still raises.

**Docs.** `@gnomad-rate-limits` in AGENT_NOTES.md (its "pathless ⇒ our bug, except absences" now has a second
exception); ENRICHER.md's gnomAD section if it states the rule; CHANGELOG under the release that carries it;
INTEGRATION_0_12.md's known issues until then.

**Built: candidate 1 (2026-12-22, on `main`).** `_errors_by_alias` and `_post_batch` take `per_subject`, the
pathless messages a caller reads as an answer, and hand them back instead of raising; only `resolve_rsids` names
`_MULTIPLE_VARIANTS_RE`, and in a batch carrying it every `null` node with no error of its own joins the
`variant_search` batch. Tested on the recorded payload reshaped as the live reply (pathless, the absence first):
the multi-allelic rsID is rerouted and placed, the absent one is searched and stays out of the result and of
`unanswered`, the answered one is kept; and a frequency batch with the same pathless message still raises. The
first test fails on the old code with the reporter's `GnomadError`. AGENT_NOTES `@gnomad-rate-limits`, ENRICHER.md's
gnomAD section and CLAUDE.md's line say the second exception.

## RM632 — `positional_rows_unjoinable` blames "more than one locus or an allele the row contradicts" when the one placement hosts the allele and only the authored `start` disagrees

**Severity** low · **Status** open — **a patch, proposed** (found by RM627's build, 2026-12-22, measuring the half locus a Cho-shaped supplement drafts) · **Owner** compiler (`compiler/positional.py`, the `positional_rows_unjoinable` detail) · *related* RM627, RM239, `@warning-text-is-api`, `@the-signal-may-already-be-firing-with-the-wrong-words`, `@old-assembly-vs-shift`

**What happens.** A `model_terms.csv` row carrying an rsID and a `start` with no `chrom` (what `draft-model-terms`
writes from a GRCh37 sheet with `Position` and an unaliased `Chromosome`) compiles. When `resolution.csv` places the
rsID at one locus that hosts the row's allele but at another `start`, the row stays unplaced and joins by rsID only,
and `positional_rows_unjoinable` gives as its reason "at more than one locus or at one the row's own allele
contradicts". Neither is true: there is one locus and it hosts the allele; what disagrees is the authored coordinate,
which `positional_identity_contradicted` also reports. The author is sent to look for a second placement or an allele
error, when the repair is to drop or correct the coordinate (RM627's `--column start=`).

**Measured** by RM627's Codex build on the metaPRS fixture, GRCh38, three cases: a matching placement fills `chrom`;
no resolution leaves the half coordinate with the warning; a conflicting `start` raises both warnings with the reason
above. Reverse restores the authored values in all three. Not yet reproduced by the lead outside that build.

**Candidate.** Split the detail by the reason the compiler withheld: several loci; an allele the locus contradicts; a
single hosting locus whose position disagrees with the authored one, the last naming the authored `start` and the
placement. The warning code and its pinned fragment stay; only the detail sentence moves. To check at the build:
whether the third reason is already decided elsewhere (the half-coordinate note) and only the wording lags.

## RM633 — `RsidStatus.live_asked` reads `True` for an rsID the answer store replayed, so a caller cannot tell a stored answer from a request that went out

**Severity** low · **Status** open — **a minor, decided: the even minor after 0.12 (0.14), candidate 1** (sized by the pm 2026-12-22: a new public field) (S245, just-module-creator, 2026-12-22, its tester's F297; read at `v0.12.3` 192a2c51; the docstring half is a patch on `main`, landed with the answer) · **Owner** enricher (`identifiers.RsidStatus`, `identifiers._check_rsids_with_history`, `eutils.EutilsClient.esummary`) · *related* RM529, `@unreachable-not-absent`, `@the-tier-that-answered-is-part-of-the-answer`

**What happens.** `identifiers.py:882` sets `status.live_asked = batch.failure is None if ask_live else None`. The answer
store sits inside `EutilsClient.esummary` (`eutils.py:337`, `SourceAnswers.read`), below the batch, so a uid answered
from the store and one fetched from `esummary.fcgi` both reach the batch as a completed answer, and both read `True`.
Only the run's `AnswerRun` usage line (`stored=1 live=0`) tells them apart, per source and release, never per rsID.
The field's comment (`identifiers.py:180`) and `check_rsids`' docstring named two cases and not this third.

**Not a wrong value under the field's contract.** With a store on, `esummary` first asks NCBI's `einfo` for dbSNP's
current build, once per source per run (`AnswerRun.release`), and replays only an answer stored under that same build.
So a `True` from a replay still means dbSNP answered this run and the answer is current for its build. What it does
not say is whether an `esummary` request went out for this rsID, which is what an attribution report needs.

**Constraint.** `True` is load-bearing: `_hint_status` (`identifiers.py:811`) sets a live verdict beside the history
lane's only when `live_asked is True`, and INTEGRATION_0_12 tells consumers `live_asked is False` means an outage (RM529). So
narrowing `True` to "a request went out" would read a replay as an outage, and is refused.

**Candidates.**

1. **A sibling field, `replayed: bool | None`** (recommended): `True` when the store answered this rsID, `False` when
   `esummary.fcgi` did, `None` without a live batch. `esummary` must hand back which uids it read from the store
   (`SourceAnswers.read`'s keys), so the batch can stamp it per rsID. New public field on a public dataclass: a minor.
2. **Docstring only** (the reporter's option 2): done as the patch half. Leaves attribution to the run-level usage line.

**Patch half, landed with the answer:** the field's comment, `check_rsids`' docstring and ENRICHER.md say that `True`
includes an answer the store replayed under the build `einfo` reported this run, and point at `AnswerRun`'s usage for
whether an `esummary` request went out.

## RM634 — `lookup_citation`'s not-open-access finding predicts what the caller can check against, and carries no code

**Severity** low · **Status** open — **a minor, decided: 0.13, candidate 1** (sized by the pm 2026-12-22: a wrong statement, reworded and coded in one step so the reporter moves once) (S246, just-module-creator, 2026-12-22, its tester's F290; read at `v0.12.3` 192a2c51) · **Owner** enricher (`lookup._check_availability`), compiler (`hints.Finding`) · *related* RM257, `@warning-text-is-api`, `@warning-code-names-the-finding`, `@finding-loses-its-code-at-a-boundary`

**What happens.** `_check_availability` (`enricher/src/just_dna_enricher/lookup.py:1503`) appends the info finding "not
open access: a quote can only be checked against the abstract, where a miss is not a verdict" whenever Europe PMC
says `is_open_access` is false and serves an abstract (`:1521`). The first half is what Europe PMC reported. The second
is a prediction about the caller, and it is false for our own literature pass: `PmcBiocClient` (RM257, S110) fetches
the body text of an article Europe PMC will not serve. The reporter's check of PMID 26287746 read PMC's BioC copy of
the whole article and still carried the finding. The function's docstring makes the same prediction.

The finding is plain text on `hints.Finding`, which has no code field, so a consumer replacing it must match its
words. module-creator matches the whole sentence (`quotes.NOT_OPEN_ACCESS`, held by a test running our
`lookup_citation`), so any reword turns its test red: a reword alone is a forced edit downstream, and a reword now
plus a code later is two.

**Candidates.**

1. **Reword and code together, in one minor** (recommended): the sentence states what was observed ("Europe PMC does
   not list this paper as open access; it serves the abstract"), and the finding carries the code
   `citation_not_open_access` (a `CodedWarning` as `Finding.message` keeps equality with the plain string, or a
   `code` field on `Finding`; the build picks, and the new member goes in INTEGRATION_0_13's old-reader table). The
   docstring loses the prediction too. The reporter moves once, from the text to the code.
2. **Reword now as a patch, code later.** Refused as the default: it ships no new information for any reader but
   forces the reporter's constant to change twice.

**Built (2026-12-23, on the `0.13` branch).** Candidate 1. `lookup_citation` reports Europe PMC's flag
and abstract without predicting what text a caller can check. The info finding carries
`citation_not_open_access` on its `CodedWarning` message. `Finding` gains no field and JSON still
carries only the text. The conditions for issuing the finding are unchanged.

**Residuals** none.

## RM635 — `haplotype_site_without_ref` counts the haplotypes that omit a site over rows validation already rejected

**Severity** low · **Status** open — **a minor, proposed** (RM593's residual, filed by the lead 2026-12-22 at its landing on `0.13`; the pm sizes) · **Owner** compiler · *related* RM593

RM593's warning names, per gene and reason, up to three sites whose `ref` the positional fill left empty, each with
how many distinct haplotypes of the gene omit it. That count is taken over every authored `haplotypes.csv` row,
including a row validation refused. A refused row has no standing in the artifact, so a count that includes it
says the gene is less complete than what ships. Withhold such rows from the count (or name them apart), and test it
with a module where one haplotype row fails validation.

## RM636 — a haplotype site with no `ref` is silent when resolution was absent, disabled or skipped for another build

**Severity** low · **Status** open — **a minor, proposed** (RM593's residual, filed by the lead 2026-12-22 at its landing on `0.13`; the pm sizes) · **Owner** compiler · *related* RM593, `@unreachable-not-absent`

RM593 warns `haplotype_site_without_ref` from the reasons the positional fill records. When no fill ran (no
`resolution.csv` injected, `--no-resolve`, or a module on a build the resolution table does not cover), no reason is
recorded and a haplotype site with an empty `ref` says nothing. An unread resolution table and a fill that ran and
left `ref` empty are different states (nobody-asked is a third state beside asked-and-absent): record the first as
its own reason so the site is still named, and test the three ways the fill can be skipped.

## RM637 — after reverse, a manual coordinate-only placement in `resolution.csv` cannot be told from RM601's copied haplotype ALTs, so the membership union withholds on both

**Severity** low · **Status** open — **a minor, proposed** (RM601's residual, filed by the lead 2026-12-22 at its landing on `0.13`; the pm sizes) · **Owner** compiler · *related* RM601, RM251, `@membership-union`, `@resolution-reversible`

RM601 lets the authored resolution row of a coordinate-only haplotype site take the site's sorted non-reference
alleles, and the membership union withholds on the module's own alleles there, since a row built from the module
cannot witness the module. Reverse keeps those rows in `resolution.csv` alone. A row an author placed by hand at a
coordinate-only site, with no `authority`, reads the same after reverse as one RM601 copied from `haplotypes.csv`, so
the union withholds on it too and the manual evidence is lost to the membership check.

What is open: a way to tell the two apart through reverse (the build named the gap, not the mechanism). Whatever
carries the distinction must survive compile, reverse, compile (P7) and stay out of `content_signature` where it is
provenance rather than a claim. Reproduce first with a module carrying one hand-placed coordinate-only row and one
copied row; if no real module carries the first, say so and park the item on that gate.

## RM638 — `test_strand` assigns its `site` parameter to the Ensembl stub without narrowing out the empty-tuple marker, so the strict type check cannot verify the fixture's value type

**Severity** low · **Status** open — **a minor, 0.13, decided** (RM615's residual, filed at its landing on 0.13, 2026-12-22; a test-only change with no public name, built with RM544's strict type check, which wants it green) · **Owner** enricher tests (`test_prs_supplement_draft.test_strand`) · *related* RM615, RM544

`test_strand` takes `site: tuple[str, str] | tuple[()] | None`, where `()` is the parametrize marker for "the stub
has no entry for rs1". It guards with `if site != ():` and then assigns `sites["rs1"] = site`. A `!=` comparison
against `()` does not narrow the union, so mypy still sees `tuple[()]` in the assigned value and the stub's value type
is unverified. The repair narrows by shape before the assignment (`if site is not None and len(site) == 2`, or an
explicit absence sentinel), with no change to what the test asserts. Found by RM615's build, which touched the test.

**Built (2026-12-22, on the `0.13` branch).** `test_strand` now assigns only `None` or a pair of alleles
to the stub. The empty tuple still leaves the key absent. The assertions are unchanged. RM638 leaves the plan.

**Residuals** none.

## RM639 — `study_effect_units_disagree` is decided in the pre-flight, so a units disagreement that only the deprecated `ensembl_cache` fill exposes at compile is never warned

**Severity** low · **Status** open — **a minor, 0.13, decided** (RM605's residual, filed at its landing on 0.13, 2026-12-22; the warning exists only on 0.13, and the path that misses it is the deprecated `ensembl_cache` reference, the one thing still compile-only, `@validate-refuses-all`) · **Owner** compiler (the RM605 units check, `compile_module`'s `ensembl_cache` fill) · *related* RM605, RM604, `@validate-refuses-all`, `@no-rerun-with-counts`

RM605 compares the effect units a site's supporting studies state (whitespace collapsed) and warns once,
`study_effect_units_disagree`, for a site whose studies still disagree. The comparison runs over the sites known
when the pre-flight runs. The deprecated `ensembl_cache` reference fills positions only inside `compile_module`,
after the pre-flight, so a site that becomes one shared locus only through that fill has its studies' units never
compared, and the module compiles without the warning. The repair runs the units comparison again after the fill,
over the sites the fill created only, deduplicated against the pre-flight's findings (`@no-rerun-with-counts`: the
warning embeds a count, so a second run over all sites would publish two numbers). Found by RM605's build.

**Built (2026-12-22, on the `0.13` branch).** After the deprecated cache fills positions, the compiler
compares the same weights joins before and after placement. One additional `study_effect_units_disagree`
warning counts only conflicting sites with a new key or a changed set of supporting studies. The
pre-flight keeps its own count. No other resolution path, strictness rule or parquet value changed.

**Residuals** none.

## RM640 — a definite PubMind draft is still `needs_upgrade`: `upgraded()` derives the ClinVar `pathogenic`/`benign` flag from any source's `clin_sig`, and the PubMind drafter deliberately leaves it blank

**Severity** low · **Status** open — **a minor, decided for 0.13, its meaning asked on the desk** (sized by the pm 2026-12-22, RM640 and RM641 as one item; default: the flags mirror the row's `clin_sig` whoever made the call, since `clinvar` is its own column and says whether ClinVar holds the variant) (a residual of RM624, filed by the lead 2026-12-22; the pm sizes it) · **Owner** format (`VariantRow.upgraded`, `derive.pathogenic_from_clin_sig`/`benign_from_clin_sig`) + enricher (`pubmind_draft`) · *related* RM624, RM134

**What happens.** RM624 made the three source-folding drafters write `direction` and `stat_significance` beside the
`state` their fold implies, so a draft is born upgraded. For ClinVar and MITOMAP the four definite calls are now fixed
points of `upgraded()`. PubMind's are not: its drafter leaves `clinvar`, `pathogenic` and `benign` blank on purpose,
because all three are ClinVar flags by their own field descriptions and PubMind is not ClinVar (ENRICHER.md, the
PubMind drafting section). `upgraded()` then fills `pathogenic` (or `benign`) from `clin_sig` through
`effective_pathogenic`, whatever source wrote `clin_sig`, so `needs_upgrade` stays true on every definite PubMind row
once its genotype is filled. Pinned at RM624's landing by
`test_folded_pubmind_axes_are_stable_and_only_the_clinvar_flag_would_change` (enricher/tests/test_pubmind_draft.py).

**The contradiction.** Either the flags are ClinVar's (the field descriptions, the PubMind drafter) and `upgraded()`
fabricates a ClinVar claim from a non-ClinVar call, or they are a lossy mirror of `clin_sig` from any source
(`derive.pathogenic_from_clin_sig`'s docstring, the MITOMAP drafter) and the PubMind drafter withholds a cell it could
fold. Both readings ship today.

**Candidates.**

1. **The flags are a mirror of `clin_sig`**: PubMind folds them as ClinVar and MITOMAP do; reword the three field
   descriptions. Drawback: a consumer reading `pathogenic=True` as "ClinVar says so" (the 0.2 meaning) is misled for
   PubMind and MITOMAP rows; drafts written after the change differ in `content_signature`.
2. **The flags are ClinVar's**: `upgraded()` derives them only where the row's `clin_sig` is ClinVar's. Drawback: a row
   does not say whose `clin_sig` it carries, so this needs the source on the row or a rule over `sources.csv`; it
   changes the marketplace's `needs_upgrade` flag on existing modules.
3. **Docs only**: say a definite PubMind draft is `needs_upgrade` by design. Drawback: the drift flow cannot tell a
   fresh PubMind draft from a 0.2-era module, RM624's own complaint.

The MITOMAP half of the same question is RM641.

**Built (2026-12-23, on the `0.13` branch).** Under the default on desk [#939](https://github.com/fogbank-isles/desk/issues/939)
(option 1), PubMind drafts fold `pathogenic` and `benign` from their own `clin_sig` through the
format's `derive` helpers. Other than the four definite calls, every call leaves both flags blank.
`clinvar` stays blank throughout. Once the genotype is filled, a definite row is a fixed point of
`upgraded()`. The compiler, upgrade rules and existing rows are unchanged.

**Residuals** none.

## RM641 — the MITOMAP drafter sets the ClinVar `pathogenic`/`benign` flags from MITOMAP's own call, including for alleles absent from the ClinVar snapshot

**Severity** low · **Status** open — **a minor, decided for 0.13, its meaning asked on the desk** (sized by the pm 2026-12-22, RM640 and RM641 as one item; default: the flags mirror the row's `clin_sig` whoever made the call, since `clinvar` is its own column and says whether ClinVar holds the variant) (a residual of RM624, filed by the lead 2026-12-22; the pm sizes it) · **Owner** enricher (`mitomap_draft`) + format (the flags' field descriptions) · *related* RM624, RM171

**What happens.** `mitomap_draft` folds MITOMAP's VCEP class into `clin_sig`, `state` (and since RM624 `direction`
and `stat_significance`), and also sets `pathogenic=True` or `benign=True` from the same call ("The 0.3 booleans are
folded from the same call, never decided independently"). The schema describes both as "ClinVar pathogenic flag" and
"ClinVar benign flag", and the PubMind drafter withholds them for exactly that reason. MITOMAP's increment over ClinVar
is the alleles ClinVar does not carry (`docs/probes/rm171_diff_strategy.md`), so for those rows the flag states a
ClinVar classification ClinVar never made.

**Why it is filed beside RM624, not fixed in it.** RM624 left the existing flag folding untouched (a patch-sized change
of drafted cells was outside its candidate 2). Whether MITOMAP should keep folding the flags turns on the same
question as RM640: are `pathogenic`/`benign` ClinVar's, or a mirror of any source's `clin_sig`? Decide the two
together.

**Candidates.**

1. **Stop folding the flags in MITOMAP**, as PubMind does. Drawback: a definite MITOMAP draft becomes
   `needs_upgrade` the way PubMind's is (RM640), unless `upgraded()` changes too.
2. **Fold them only where the ClinVar snapshot carries the allele.** Drawback: the drafter then reads ClinVar to write
   a MITOMAP row, a second source in one provider's output.
3. **Keep them, and reword the field descriptions** (RM640's candidate 1). Drawback: the 0.2 meaning of the flags
   is lost for every non-ClinVar drafter.

**Built (2026-12-23, on the `0.13` branch).** The default on desk [#939](https://github.com/fogbank-isles/desk/issues/939)
(option 1, candidate 3 here) keeps MITOMAP's fold even for alleles absent from the ClinVar snapshot.
The field descriptions distinguish the row's call from ClinVar membership. Tests compare both
flags with the format's `derive` helpers. MITOMAP's output and the `clinvar` field are unchanged.
The MITOMAP and ClinVar drafters now call those helpers instead of their own copies of the rule
(the lead, at review), so the three drafters and `upgraded()` share one mapping.

**Residuals** none.

## RM642 — a live CPIC recommendation carries the whole per-gene activity-score map where the snapshot route carries that gene's score as text

**Severity** low · **Status** open — **a minor, proposed** (a residual of RM544 slice 3, filed by the lead 2026-12-22; the pm sizes it) · **Owner** enricher (`cpic.CpicClient` recommendations, `cpic_build`) · *related* RM544

**What happens.** CPIC's `recommendation` rows hold `activityscore` as a map from gene to score. The snapshot builder
(`cpic_build`) picks the asked gene's entry and stores it as text (`_score_text(scores.get(gene))`). The live client's
recommendation lookup passes the whole map through as `activity_score=(row.get("activityscore") or None)`. Before
RM544 the field was annotated `str | None`, so the annotation was false on the live route. RM544's strict typing made it
honest by widening `CpicRecommendation.activity_score` to `str | dict[str, str] | None`, and it changed no value.

**Why it is filed, not fixed in RM544.** Picking the gene's entry in the live client changes what that route returns, a
behaviour change that a typing pass may not make (slice 3's brief, item 3). The fix: select `scores.get(gene)` through
the builder's `_score_text` on both routes, narrow the field back to `str | None`, and add a test that the live and
snapshot routes give equal recommendations for one gene-drug pair from a recorded CPIC response.

## RM643 — `placement.locus_key` stringifies a missing cell, so an absent `ref` or `alts` and the literal text `None` are one key

**Severity** low · **Status** open — **a minor, proposed** (a residual of RM544 slice 3, filed by the lead 2026-12-22; the pm sizes it) · **Owner** enricher (`placement.locus_key` and its callers in `placement`, `prs_supplement_draft`, `enrich.orchestration`) · *related* RM544

**What happens.** `locus_key` builds the key that finds a row's placement verdict again after the hosting filter as
`(str(chrom), int(start or 0), str(ref), str(alts))`. A locus with no `ref` keys as `"None"`, and one with no `start`
as position 0. Both are the same key as a real cell holding that text or value. The key is neither normalized nor
three-valued: an absent cell should stay absent (`None`) in the key. It should not become text, as CLAUDE.md's
"anything keyed is normalized" (D5) and "`None` is never `False`" require.

**Why it is filed, not fixed in RM544.** RM544's typing pass kept the existing key (changing it is outside a typing
pass). The fix: key on `tuple[str | None, int | None, str | None, str | None]` built through `just_dna_format.keys`,
with a test where a locus with an absent `ref` and one whose `ref` cell is `None` as text get different verdicts.

## RM644 — the AlphaGenome Atlas client types protoc's generated messages by hand-written protocols, where `protoc --pyi_out` would generate them

**Severity** low · **Status** open — **a minor, proposed** (a residual of RM544 slice 3, filed by the lead 2026-12-22; the pm sizes it) · **Owner** enricher (`atlas_client`, the build that generates `just_dna_enricher.generated.*`) · *related* RM544

**What happens.** The generated gRPC modules (`atlas_service_pb2`, `dna_model_pb2`, `*_pb2_grpc`) have no type
information. RM544 slice 3 left them out of strict mypy (`ignore_errors` on `just_dna_enricher.generated.*`). To type
the client against them, it wrote twenty `Protocol` classes in `atlas_client.py` (`_Message`, `_DnaMessages`,
`_Requests`, `_Variant`, `_Page`, `_Rpc`, ...). It also added a runtime `isinstance` check that raises
`TypeError` when `dna_model_pb2` lacks the bindings. These protocols are a second copy of the `.proto` schema, written
by hand, and nothing checks them against the generated code: a field renamed upstream type-checks and fails at run time.

**The fix.** Generate the stubs with the messages (`--pyi_out` beside `--python_out`, and `mypy-protobuf`'s
`--mypy_grpc_out` for the service stubs if `grpc-stubs` does not cover them). Delete the hand-written protocols and
the runtime check. Lift the `generated.*` override for the `.pyi` files. Test: mypy over `atlas_client` with the
protocols removed.

## RM645 — `test_group_requires_a_known_kind` compares `groups` and `group_kinds` in one chained `==`, two dicts of different value types

**Severity** low · **Status** open — **a minor, proposed** (a residual of RM544 slice 3, filed by the lead 2026-12-22; the pm sizes it) · **Owner** enricher tests (`test_prs_supplement_draft.py`) · *related* RM544, RM638

**What happens.** `assert result.groups == result.group_kinds == {}` in `enricher/tests/test_prs_supplement_draft.py`
compares `dict[str, list[str]]` with `dict[str, str]`, and mypy reports `comparison-overlap` when it reads the file.
The assertion holds only because both are empty. It reads as "the two maps are equal", which is never what it means.
Tests are outside `[tool.mypy] files`, so the gate is green. The finding shows only when a test file is checked by name.

**The fix.** Two assertions, `result.groups == {}` and `result.group_kinds == {}`. The same sweep looks for other
chained equalities across differently typed values in the enricher tests, which become reachable if the tests ever
join mypy's scope.

## RM646 — a 200 whose JSON has the wrong shape reaches a client's caller as `TypeError`, outside the client's exception contract

**Severity** low · **Status** open — **a minor, decided: 0.13** (sized by the pm 2026-12-22: a breach of the clients' written contract, on the readers RM544 touched) (a residual of RM544 slice 3, filed by the lead 2026-12-22; the pm sizes it) · **Owner** enricher (the network clients: `gnomad`, `ensembl`, `litvar`, `eutils`, `strchive`; the readers `net._json_object`/`_json_array`, `parquet_reads._required_text`) · *related* RM544, `@client-exception-contract`

**What happens.** A successful reply whose JSON parses but holds the wrong type at a node (a list where a variant
object belongs) raises `TypeError` from the shape reader the client calls. Reproduced on `build/rm544p3` (e0bd139a):
`GnomadClient.resolve_rsids(["rs429358"])` over an `httpx.MockTransport` answering
`200 {"data": {"v0": ["not", "an", "object"]}}` raises `TypeError: Expected a variant, received list`. It is not a
`GnomadError` and not an unanswered subject. The same readers sit on response bodies in `ensembl` (`_parse_rest_mappings`,
the variation record), `litvar` (the PMID and ClinGen id lists), `eutils` (the esummary records) and `strchive`
(the locus record).

**Not new in RM544.** Before slice 3 the same reply raised `AttributeError` at `node.get(...)` on the list. Slice 3
only made the type and the message explicit. A typing pass may not change what a client raises, so it is filed here.

**The rule it breaks.** `@client-exception-contract`: a 200 that is not JSON is a fourth leg, and a client withholding
on it withholds here too. A JSON reply of the wrong shape is the same leg one step later. The repair is to translate the
reader's `TypeError` at each client's parse site into that client's own unavailable or withheld outcome, never to catch
`TypeError` broadly. Before retyping, grep for handlers catching `TypeError` or `AttributeError` around these calls,
since some may be load-bearing. The test runs the contract over every client from a recorded wrong-shaped reply, not one
method on one client.

**Built (2026-12-23, on the `0.13` branch).** The sweep covered every client that decodes a reply.
The shared JSON readers name a wrong node with `UnexpectedJsonShape`. Each client translates it
at the parse site to its own chained error or withheld answer, without retrying. The contract test
exercises unreadable bodies and wrong-shaped replies, including nested records, and checks that a
bad record in a PMC ID conversion batch leaves the other answers intact. It also covers STRchive's
local catalogue. An AST guard checks the handlers. Snapshot text errors, the wire format and the
retry policies are unchanged.

**Built (2026-12-23, on the `0.13` branch, review round 1).** The shared readers now check
text, numbers and booleans where clients use them, including the GWAS next link and OLS4's
obsolete flag. The ClinVar-GKM index and manifest refuse malformed metadata. Ensembl clients
remember unreadable stored answers for the run. The contract test changes individual values
in recorded replies, checks that good neighbours survive a bad record and replays corrupt
entries twice. This adds no retries, store migration or change to the wire format.

**Residuals** none.

## RM647 — `dbsnp_history` declares no rsID compare, and its reader reads a bare number as another rsID

**Severity** low · **Status** open — **a patch and a minor, decided** (sized by the pm 2026-12-23: part 1 a patch on `main`, the next one, since a public call answers with another rsID's record; parts 2 and 3 the even minor after 0.12 (0.14), new wire text the registry compares) (S247, just-dna-registry's correspondence seat, 2026-12-22, read from code while building its 0.39.2 lane route; reproduced 2026-12-23 at 1da5ca04) · **Owner** enricher (`dbsnp_history._lookup`, `key_compare.KEY_COMPARES`, `remote.REMOTE_LANES`) · *related* RM430, RM431, RM459, RM514, RM515, `@anything-keyed-is-normalized`, `@roster-is-as-wide-as-the-tables-it-reads`

**What happens.** The published `dbsnp_history` lane (`just-dna-seq/dbsnp_history`) keys both of its tables,
`merged(rs, target)` and `unsupported(rs, chrom, start, ref, alts)`, on `rs` as a BIGINT. Its one reader,
`dbsnp_history._lookup` (`enricher/src/just_dna_enricher/dbsnp_history.py:63`), joins on
`history.rs = try_cast(substr(asked.rsid, 3) AS BIGINT)`: it drops the first two characters of whatever it is given.
Two consequences:

1. **A bare number is read as a different rsID.** Probed with a two-row `merged` table (`rs` 12345 → 999, 345 → 777):
   `rs12345` and `RS12345` answer 999; `12345` answers **777**, rs345's record, with nothing said; ` rs12345` (a
   leading space) answers nothing. Every other keyed reader reads an asked rsID through `key_compare._rsid_token`
   (`334` is `rs334`), so this lane alone reads the same key two ways. Not reachable from `enrich`: an authored rsID
   is validated `rs<digits>` first. Reachable through the public `identifiers.check_rsids` and
   `identifiers.classify_rsid`, which pass a caller's id straight through, and through `lookup.lookup_variant`
   (`_check_rsid_currency`, `lookup.py:627`), where the registry measured it in a real run on enricher 0.12.1
   (2026-12-23, its message 654133656): `lookup_variant(rsid="12332", offline=True)` answers merged into
   rs121909001, rs332's record. A test of part 1 goes through these public routes, not only `_lookup`.
2. **No compare is declared.** `KEY_COMPARES` (`key_compare.py:202`) has no `dbsnp_history` entry, so
   `lane_compare("dbsnp_history", "merged", "rs")` is `EXACT`, which is not what the reader does. `KEY_COMPARES` exists
   so that a local reader and a remote holder cannot compare apart (RM430's follow-up), and here the reader does not
   build its SQL from it. The registry's lane route has spelled its own `rs` reading since its 0.39.2, and it differs
   from ours on the bare number: the drift that `KEY_COMPARES` was made to end.
3. **`REMOTE_LANES`** (`remote.py:257`) does not list the lane, and the comment above it (`:250-255`), which names
   the lanes kept out on purpose and why, does not name this one.

**Candidates.**

1. **Part 1, a patch:** `_lookup` reads each asked id through `_rsid_token` and asks with the digits after it, so a
   bare number is the rsID it names and surrounding space is not a miss. No new surface. A test over the spellings
   above, the wrong-record case first.
2. **Part 2, a minor** (recommended with part 1): declare the reading. A `KEY_COMPARES["dbsnp_history"]` entry for
   `rs` on both tables, whose compare reads the key as an rsID and compares its number with the BIGINT cell, and
   `_lookup` built from that entry as the other keyed readers are. A new compare means a new `KeyCompare.described`
   wording, which is wire text the registry compares byte for byte: a cross-repository change, so a minor, with a
   line in that release's integration note. The registry then reads ours and drops its own reading.
3. **Part 3, with part 2:** say whether a holder reads the lane remotely. Recommended: **not yet**, as one line in the
   comment at `remote.py:250` (its readers are the rsID currency check and the placement fallback, both inside
   `enrich`), until a reader outside `enrich` asks for it. Listing it adds the remote route and its tests, a minor of
   its own.

Refused: answering the registry's question by documenting `substr(…, 3)` as the compare. That writes the misread into
the contract.

**Built, part 1 (2026-12-23, on the `main` branch, a patch).** `dbsnp_history._lookup` reads each asked id through
`key_compare._rsid_token`, as every other keyed reader does, and joins on the number after it, keying each answer by
the id as asked. A bare number is the rsID it names and surrounding space is no longer a miss. The tests ask the
reader directly (the wrong-record case first: `12345` once answered rs345's record) and through the public route the
registry measured, `lookup_variant(rsid=..., offline=True)` over the history lane built from the recorded dbSNP
sample, where a bare number now answers what its `rs`-prefixed spelling answers. Parts 2 and 3 stay open for 0.14.
Part 1 ships in 0.13.0, whose cut took `main` in; the entry stays open for parts 2 and 3.

**Residuals** none to file: parts 2 and 3 stay open in this entry for 0.14.

## RM648 — a module has nowhere to state how heritable its trait is

**Severity** low · **Status** open — **a minor, decided: the even minor after 0.14 (0.16), candidate 2** (sized by the pm 2026-12-23: a new authored table kind, the dearest shape, asked for the night 0.14's build began; the curators keep their own table and nothing waits) (S248, just-module-creator's liaison seat for just-dna-curation, raised by antonkulaga on just-module-creator#15, 2026-12-23) · **Owner** format (a new table kind and its row model), compiler (its parquet and the round trip) · *related* `@rm47-bin-cites`, `@pmid-vs-pmcid`, `@an-absent-input-is-the-unknown-arm-and-a-malformed-one-is-the-refusal`, `@optional-column-legal`

**What is missing.** A module's report section shows an effect ("five times the odds") with nothing beside it to say
whether the trait is 1 % or 70 % heritable. Neither `ModuleInfo` nor `ModuleSpecConfig` has a field for it, both are
`extra="forbid"`, and no authored table carries it, so a curator's figures reach a reader only as README prose and a
report (just-dna-lite's) that wants to draw an interval would have to parse prose. The curators of just-dna-curation
keep the figures today as a range and a kind in a table of their own, beside the spec, that nothing carries into the
artifact.

**Three properties any shape must keep** (the asker's, each one this format already holds elsewhere):

1. **A point is not an interval.** One reported figure is `low == high`; widening it invents an uncertainty nobody
   measured.
2. **Twin (or family) and SNP-based heritability are not interchangeable.** They are routinely a factor of two apart
   for one trait, and one module may state both. A closed vocabulary keeps a chart from putting them on one axis.
3. **No figure is not a figure of zero, and the absences differ**: not yet estimated, against not applicable (a section
   read from one person's pair of alleles, a monogenic or pharmacogenetic result, where population variance is not the
   question). The house's three-valued algebra, applied to a cell.

**Candidates** (the asker's three, none preferred by them).

1. **Optional fields on `ModuleInfo`.** Refused. One kind only, so two estimates need repeated fields; and
   `ModuleInfo` is the module's name and display block, which `content_signature` leaves out (Principle 4). A
   heritability figure is a cited claim about the trait, so it belongs inside content identity, as every authored
   table is.
2. **An optional authored table, `heritability.csv`** (recommended). One row per `kind` per module (per report
   section, which today is the module). Columns: `kind` (closed: twin or family against SNP-based; exact tokens
   audited against later kinds before they are fixed, Principle 5), `low` and `high` (shares of variance, 0 to 1,
   `low <= high`, both or neither), `status` (closed: estimated, not estimated, not applicable; `estimated` requires
   both bounds and the others refuse them), `pmid` with `doi` (cited on the row, the `NONE`-plus-DOI rule the other
   citing tables follow, since the claim is finer than `studies.csv`'s `(rsid, pmid)` key), and `note`. An absent
   table is the unknown arm: nothing stated. A parquet beside it keeps the round trip (Principle 7). An optional
   table is minor-legal (Principles 3 and 8); its authored cost (Principle 9) falls only on a module that uses it.
   A `section` key, should a module ever carry more than one report section, would be an additive column later.
3. **A list in `module_spec.yaml`.** Refused: the YAML is the module's configuration, while claims with citations live
   in tables, where the citation checks already read them.

**Downstream.** just-module-creator wraps it once it ships (`describe_table`, `describe_spec_file`, its `module-voice`
skill); just-dna-lite's report draws it. Nothing waits on it meanwhile: the curators keep their own table.

## RM649 — a consumer is told that phased calls settle an ambiguous diplotype, and they do so only inside one phase set

**Severity** medium · **Status** open — **a patch, decided** (filed and sized by the pm 2026-12-23, from its phasing survey; the next patch on `main`) · **Owner** compiler (`table_checks`, the `diplotype_phase_ambiguous` text), docs (CONSUMING.md, USE_CASES.md) · *related* RM266, RM63, RM28, `@warning-text-is-api`

**What happens.** `diplotype_phase_ambiguous` ends "A consumer with unphased calls must withhold rather than pick one; a
phased consumer resolves it." A phased consumer resolves it only when every site that tells the two pairs apart lies in
one phase set. A read-backed caller cuts a long gene into several sets. The calls then carry pipes, and which copy of the
first set goes with which copy of the second is unknown. An app that follows the sentence picks one of two opposite
conclusions. CONSUMING.md does not mention phase, and USE_CASES.md § 1c answers "No gap" from the `A|G` genotype form,
which RM63 showed names no homolog.

**The repair.** The warning's published phrases stay, and its last clause gains "where the sites share one phase set".
CONSUMING.md gains a short section with the five rules of [VCF_PHASING](probes/VCF_PHASING.md) § 2, said for diplotypes:
compare by haplotype name, `PSL` by name and `PS` by chromosome, set and slot, and withhold otherwise. USE_CASES.md's
line says what is enabled (a diplotype table) and what the consumer must check.

**Not taken.** A `requires_phase` column (refused at RM28: it restates what the tables determine). A check here: the
compiler holds no calls.

**Tests.** The warning still matches its published phrase and carries the new clause.

## RM650 — `content_signature` hashes a gene symbol as spelled, so two modules differing only by a gene's case differ in identity

**Severity** low · **Status** open — **a minor, parked** (RM545's parked residual, filed as its own item at the 0.13.0 cut, 2026-12-23, on the pm's word) · **Owner** format, compiler · *related* RM545, RM543, D5, `@anything-keyed-is-normalized`

**What it is.** RM545 part 1 folds a DOI and an ontology CURIE to their key form inside `content_signature`; the gene
symbol was left out. HGNC symbols are mixed case (`C9orf72`), so no case rule is canonical: upper-casing, as RM543
first did, moved a correctly spelled module's identity and was reverted before the 0.12.0 cut (2842eb91). The
canonical spelling needs an HGNC symbol table, which the format tier does not hold offline.

**Parked until** either holds: an HGNC symbol table is readable without a network in the compile path, or a consumer
reports two modules that differ only by a gene's case. Both can be met before this item ships: the first by a
snapshot lane the compile path may read, the second by any report.

# Not format scope

Listed so they are not mistaken for format scope, and so nobody re-proposes them.


## RM7 — Evaluation-output / report-card schema

**Severity** — · **Status** **not format scope** — a consumer contract · **Owner** consumer
(`just-dna-lite`) · **Motivating case** verification harness (§1a)

For the verification harness — **NOT a format task.** Per-sample results are a *measurement*, so
by the data-agnostic north star this is a **consumer** contract (`just-dna-lite`), listed here
only so it is not mistaken for format scope.

**Corpus (S115, 2026-09-26).** The first output shape a shipped caller produced, recorded here as
ground truth for whatever RM7 settles on (in the consumer, not the format): a four-state `status`
(`called` / `ambiguous` / `not_assessable` / `no_match` — never silence, never a reference default);
`phenotype` set only when every consistent diplotype agrees; the consistent candidates; a tri-state
per-site evidence list (`called` / `restored_hom_ref` / `no_call`); and a `phase_would_decide`
predicate. The one artifact question it raised — a per-gene defining-site set — resolved (b): it is
the union of the gene's `haplotypes` rows, derivable by any reader, so it stays out of the format
(`@derived-not-stored`).

## Annotating core, not format scope (the 0.5 source assessment)

RM7 and RM13 are listed above so they are not mistaken for format scope. The same needs saying about
roughly half of every annotation source assessed in 0.5 — the half that **calls or interprets**. A
module supplies annotation tables; the measurement arrives from the consumer at query time, so none of
the following can land in these libs no matter how useful it is:

- **Star-allele callers** — PharmCAT, and Cyrius / PyPGx for the CYP2D6 case PharmCAT punts on. These
  turn a VCF or a BAM into a diplotype call: measurement. What *does* belong here is their **data** —
  the CPIC allele definitions PharmCAT ships — which is why the drafting helper reads them. Note that
  routing through PharmCAT does not launder the terms: its definitions are CPIC's, so the ClinPGx
  no-sale clause still applies.
- **Running splice or missense predictors**, and choosing their thresholds. A SpliceAI delta of 0.2 vs
  0.5 is an interpretation policy, not an annotation; RM23 carries the score and the dataset, never a
  verdict.
- **ACMG rule application and incidental-findings reporting policy.** The format carries `acmg_sf` as a
  flag and (since 0.5) validates it against the published list; deciding what to report to
  whom is the consumer's.
- **Lay-language rendering.** A module already carries the ontology CURIE and a human `conclusion`;
  turning a MONDO term into patient-facing prose is a presentation concern. Author-written lay text is a
  different thing, annotation data a curator signs, and is filed as RM302.

**Cross-repo (tracked elsewhere):** **just-dna-marketplace** — take `just-dna-compiler` as the M4
publish dependency; serve `logs` via the files endpoint; render the cross-version provenance union
(`aggregate.aggregate_provenance`) on the module-detail view.


# Trackers

## The 1.0 cleanup (candidate tracker)

The **compatibility policy** — additive within a major, breaking cleanup only at a major bump, the
two-step deprecate→remove default — is a durable rule in [CONSTITUTION.md](CONSTITUTION.md)
(Principle 3). This is the **living tracker** of concrete items queued for the `→ 1.0` break; add
candidates as they surface.

**Additivity has two axes.** A new version may expand the **column-set** (new optional columns) *and*
the **row-set** (one authored row compiling to several — e.g. a one-to-many rsid → one row per locus).
Both are minor-legal: a new **optional** column leaves the authored identity untouched (it is omitted
from `content_signature`) and moves only a recompile's `artifact.digest`, which P4 already scopes to a
fixed `compiler_version`. Row-set expansion changes identity
*cardinality* but is **not** a schema break: it is resolver behavior pinned on the `compiler_version`
axis (P4 already pins the digest to the resolved reference), so the GRCh38 expansion ships now. Only
the *build-aware* generalization (which/how-many loci per build, cross-build annotatability) is RM15.
The idea is to pile genuinely rule-tripping edge-cases (requiredness demotions, retypes, identity-key
*semantics* changes) on the 1.0/RM15 piles instead of forcing them into a minor.

**The cadence changed on 2026-08-12 and this tracker is read under the new one** (CONSTITUTION § 0.6
amendment). Retirement is *deprecate in a minor, remove at the next major* — so an item whose
replacement already exists gets its warn-only deprecation in a 0.x release and **disappears at 1.0**,
rather than being deprecated at 1.0 and lingering to 2.0. The exception is written into the principle:
a deprecation must be **actionable**, so anything Principle 8 still makes mandatory — `VariantRow.state`,
the `pathogenic`/`benign` booleans — cannot be deprecated while an author has no way to stop setting it.
Those keep the old shape (demoted and deprecated at 1.0, removed at 2.0) because P8 blocks them, not
because the cadence does. Every entry below that says "deprecate at 1.0" should be re-read with that
distinction in mind, and moved forward where nothing blocks it.

Every item here also owes an **upgrade line** under RM52 — written when the item lands, not when the
release is assembled.

Version-axis note: `schema_version` is `"1.0"` while the packages are `0.x` (now `0.5.0`). At `1.0`,
either align them or document explicitly that they track different things (wire format vs. package
release).

### RM135 — `ProvenanceItem.outranks` is superseded by the overlay, and one of them has to go

**Severity** low-medium · **Status** queued for 1.0 — **filed 2026-08-28 by
[PROPOSAL_0_7](proposals/PROPOSAL_0_7.md#rm124--an-authors-correction-to-a-derived-table-has-nowhere-to-live-except-inside-it)**,
which decided the succession rather than the merge · **Owner** format

RM124's `overrides.csv` records an authored value beating a source, with prose. `ProvenanceItem.outranks`
— `{column: why}`, shipped by S52 — records an authored value beating a source, with prose. They are one
concept in two files, split on authored-versus-derived, and Principle 5 says decide before either grows a
second field. The proposal decided: **both stand in 0.7 and the unification lands here.**

**The rule that survives is the simpler one — the *existence* of an override in an authored table
auto-beats the derived value**, with no separate declaration to write. By Venn diagram the overlay's logic
is a partial superset of what `outranks` allows and reaches it more directly, so once an author controls
both derived overrides and authored tables the `outranks` knob has nothing left to do.

**Why the deprecation is not in 0.7, and this is the part to re-read under the cadence note above.** The
two-step default would put a warn-only deprecation in a minor and the removal here. It cannot, yet: the
overlay covers *derived* tables and `outranks` covers an *authored* cell, so until the overlay's semantics
reach authored tables — which is this item — an author warned off `outranks` has nowhere to go, and
Principle 3 says a deprecation belongs in a minor only where its audience can act on it. **The warning
ships with the replacement, in whichever minor extends the overlay to authored tables; the removal is
here.** That ordering is the item's own upgrade line under RM52.

### `module.version` — refusing a digitless version

**Severity** low-medium · **Status** queued for 1.0 — **filed here on 2026-08-21 by the RM103 split**,
and filed as a charter question rather than as a fix

Split off [RM103](ROADMAP_HISTORY.md#rm103--the-manifest-now-records-the-version-that-was-read-not-only-the-one-that-was-invented),
whose additive half stays open as a minor. `normalize_version("abc")` returns `"0.0.0"` — a legal
SemVer and a plausible pre-release marker — and it reaches `identity.version` in a published
`manifest.json`. Refusing it instead is the cleanest end state and is the reporter's implicit ask; the
coercion for every **digit-bearing** case (`v2`, `3`, `1.5`, `v1.2.3-beta`) is RM17's decision and
stays.

**It is here because the two readings of the charter disagree, and nothing had made them argue.**
Precedent says minor: RM50 and RM48 both shipped new refusals in **0.6.0** as minor work, and
INTEGRATION_0_6 § 1 lists them under *"two checks can newly refuse an author's spec"*. Principle 8's
purpose says major: its forbidden-moves clause exists so that nothing previously valid becomes
invalid, and a spec that compiles today failing tomorrow is exactly that. **The clause is written about
*fields* — requiredness and retyping — and a new refusal on a *value* is an axis it does not name**,
which is why both readings are defensible and why neither is written down.

Filing it here takes the conservative branch by default. That is a decision worth revisiting
deliberately rather than by precedent, because the answer governs RM50 and RM48 retroactively and every
future check: **if a new value-refusal is minor-legal, say so in the Constitution; if it is not, two
0.6.0 changes were mis-sized.** Whoever picks this up should settle the general rule first and let
`module.version` fall out of it.

### `trait_efo_id` is named for one ontology and accepts every ontology

**Severity** low · **Status** queued for 1.0 — **filed 2026-08-31 by the maintainer** after the name
misled a provider in this tree · **Owner** format (+ every consumer reading the column by name)

The column takes any ontology CURIE and always has: `validate_trait_ids` enforces only a
`PREFIX:LOCAL` / `PREFIX_LOCAL` shape, the cell is multi-valued, and the field's own description reads
*"EFO/MONDO/OBA/HP trait ontology id(s)"*. `HP:0000006`, `MONDO:0005265`, `DOID:1612` and
`OBA:2040158` are all legal today, singly or together. The name says EFO because it matches just-prs's
column, and that is the whole of the reason.

**A name is a claim, and this one is read as a restriction.** The CIViC provider withheld a `DOID:` id
from the column on the reasoning that a DOID in an EFO column would be a wrong identifier, and put it
in `conclusion` prose instead — losing a joinable id on **every row it drafted**, since every CIViC
germline row carries a DOID. That is the same class as an analogy in a field description being taken
for a rule: the field was doing its job and the label was not. It has been fixed at the provider and
the rule is now stated in [SCHEMAS.md § Conventions](SCHEMAS.md#conventions-the-idioms-every-model-obeys),
but the durable repair is the name.

**It is here rather than in a minor because a rename is a removal plus an addition**, and removal is
what P3/P8 reserve for a major — a consumer selecting `trait_efo_id` by name breaks the moment the old
name goes. The additive half (a new `trait_id` column) is minor-legal on its own and is deliberately
**not** proposed: two spellings of one fact is the overloading P5 forbids, and a deprecation window
that leaves both columns readable is exactly the state this tracker exists to end. So it waits, and
lands as one rename with the removal.

**Two things for whoever takes it.** The successor name should not encode an ontology at all —
`trait_id` — and the description should keep naming the accepted prefixes, because the next provider
will read the name first. And the rename has to move with the reserved-namespace and
`authoring_reference` surfaces together, since a consumer's column list is generated from the model
rather than hand-kept.

### `stats`' scalar counters read `0` where the table is absent, and cannot say "inapplicable"

**Severity** low-medium · **Status** queued for 1.0 — **filed here on 2026-08-24 from S72**, because
the fix is a retype of published fields and nothing smaller reaches it

`variant_stats` derives `variant_count`, `unique_rsids`, `study_count` and the ClinVar counts from
`variants.csv` alone, so a module led by any other kind publishes `0` for all of them. Measured on a
**1,482-row `pharm_variants.csv`** module: `variant_count: 0`, `unique_rsids: 0`, `study_count: 0`.

**`unique_rsids: 0` is the one that is simply false rather than merely narrow**, and the reporter is
right about why: `rsid` is the first authored column of `pharm_variants.csv` and 1,482 rows carry one,
so the counter reports none of something that is there. `variant_count: 0` for a module with no
`variants.csv` is *true* and unhelpful; this one is untrue.

**The ask is `None` where the table is absent, and it is a retype.** `Stats.variant_count` and its
siblings are `int` with a default of `0` in a **published** `manifest.json`, so widening to
`int | None` breaks any reader that compares or sums them — P3 names retyping as major-only precisely
for that, and this is the ordinary case rather than a stretch of the rule. The same holds one layer
down for `ValidationResult.stats`: the dict is `dict[str, Any]`, so nothing retypes formally, but its
keys are a documented contract and changing `0` to `None` breaks the same arithmetic. Sizing it as a
minor because "the field is only advisory" is the move RM127 recorded as the tempting one.

**It is the right end state, though, and that is why it is filed rather than refused.** The reporter's
framing is our own rule in our own output: `VerificationRecord`'s docstring says *"`subjects=0` with no
`skipped` means the check ran and had nothing in scope, which is not the same as not running"*, and
`stats` inverts it — a consumer cannot tell *counted, and the answer is none* from *this counter does
not apply here*. A registry keying a facet off either inherits the collapse, which is the S57 failure
one field over.

**What shipped instead, and it is not a substitute.** `row_count` (documented, family-independent) and
`table_rows` (promoted from de-facto to contract) give a caller the honest number today, and the field
description now says in terms that `0` in the scalar counters means *no `variants.csv` rows* and never
*no data*. That makes the counters readable; it does not make them correct.

**Decide it with the `module.version` refusal above**, which is the other charter question on this
tracker: both turn on how far P3/P8's field-shaped clauses reach, and answering one without the other
is how two defensible readings stay unwritten.

### `VariantRow.variant_key` / `authored_ident` are inside `content_signature`; the 0.6 stamped fields are not

**Severity** low · **Status** queued for 1.0 — align the two, one way or the other

Surfaced by RM43 (0.6) rather than designed: the three positional models gained stamped, parquet-only
`variant_key` and `authored_ident` columns, and they had to be declared `Field(exclude=True)`. Declaring
them plainly **moves `content_signature` on all five positional-table modules**, because
`integrity.content_signature` hashes `model_dump(exclude_none=True)` and a *stamped* field is never
`None` — so it lands in the authored identity, which is exactly what the stamped-column mechanism exists
to keep it out of. `_build_table` reads the values off the row instead, so the columns still reach
parquet.

`VariantRow`'s own two are **not** excluded and therefore *are* inside its `content_signature`,
grandfathered: they predate the mechanism being generalized, and changing them now would move the
authored identity of every SNP-core module ever published. So one model hashes its stamped fields and
three do not, for no reason a reader could derive. **Disposition:** at 1.0, exclude `VariantRow`'s two as
well (the honest shape — a compiler-stamped value is not authored content) and accept that every 0.x
`content_signature` moves once, under the major's documented upgrade procedure. The alternative —
un-excluding the three new ones — is strictly worse: it would put machine-filled coordinates into the
authored identity and defeat RM43's whole reason for existing. Owes an RM52 upgrade line either way,
since a moved `content_signature` breaks content-dedup across the boundary.

### `VariantRow.state`

**Severity** medium · **Status** queued for 1.0 — deprecate; remove at 2.0

Overloaded legacy field; a derived alias of `direction` since 0.3. **Disposition:** Deprecate at
1.0 (still read) → remove at 2.0, once consumers read `direction`/`stat_significance`. **This keeps the
pre-amendment shape for a reason, and is not stale:** the field is still *required*, so a deprecation
warning in a 0.x minor would fire on every module in existence and name nothing the author is permitted
to stop doing. P8 is the blocker, not the cadence — the demotion and the deprecation land together at
1.0, and removal falls to 2.0.

### `state` values `alt` / `ref`

**Severity** low · **Status** queued for 1.0 — drop from the read-vocabulary

Genotype-relative descriptors that never belonged; recoverable from `ref`/`alts`/`genotype`; not
emitted since 0.3. **Disposition:** Drop from the accepted read-vocabulary at 1.0.

### `VariantRow.pathogenic` / `benign` booleans

**Severity** medium · **Status** queued for 1.0 — deprecate; remove at 2.0

Lossy (can't express `likely_*`/`uncertain`); derived aliases of `clin_sig` since 0.3 (now
materialized tri-state). **Disposition:** Deprecate at 1.0 → remove at 2.0. (`clinvar` provenance
boolean stays.) Same P8 blocker as `state` above — required/authoritative today, so the deprecation
cannot move into a minor however cheap warn-only is.

### `StudyRow.p_value: str`

**Severity** low · **Status** queued for 1.0 — retype (`p_value_num` shipped in 0.5)

Untyped string holding a number; can't be compared/sorted numerically. **Disposition:** Add a
numeric companion in 0.x if needed; retype/remove the string at 1.0 (breaking).

### `weights.parquet` `end` column

**Severity** low · **Status** split by the charter amendment — **wiring it is 0.6; removing it is 1.0**

Always set equal to `start` — no source column feeds it. **Disposition:** wire it to a real end
coordinate (an additive change to an existing optional column, so a minor) or remove it outright at 1.0
(removal is what the amended rule reserves for a major). **Re-examined in 0.5 and
deliberately left here** rather than wired inside the window: wiring a second coordinate buys an
off-by-one unless the first one's convention is unambiguous, and half of that was still open — every
tier *stored* Ensembl's 1-based position while `VariantRow.start`'s own description said "0-based",
which is the text `describe`/`requirements`/`reference` print at an author.

That half is now closed: the authored `start` descriptions say 1-based VCF POS, and
`schema/tests/test_coordinate_convention.py` pins the prose to what the minting code actually does.
What remains is the genuine design question — whether an `end` is interbase-half-open (VRS) or
inclusive (VCF-ish), which is the same choice RM15 has to make for a build-agnostic identity, so the
two stay paired.

### `weights.parquet` `likely_pathogenic` / `likely_benign`

**Severity** low · **Status** queued for 1.0 — remove; wiring rejected in 0.5

Always `False`; no CSV column feeds them — dead output. **Disposition:** Remove at 1.0, or wire to
the `clin_sig` tier. **Re-examined in 0.5: removal is the answer, and wiring was rejected.**
`clin_sig` is itself materialized into `weights.parquet` and `derive.pathogenic_from_clin_sig`
already maps `likely_pathogenic → True`, so a wired column would tell a consumer nothing it cannot
already read. That argument is unchanged by the charter amendment — wiring is cheap now and still
pointless — while the **removal** stays major, which is the half the amendment does speak to.

### `VariantRow.weight` vs `effect_size`

**Severity** low · **Status** queued for 1.0 — review only

Potential confusion — module-local score vs published magnitude (both kept, documented).
**Disposition:** Review at 1.0 whether `weight` stays or is subsumed by `effect_size`. Evidence for
that review is in § D5 of the consumer-note triage below: a real module (`superhuman`) authors
`weight` on none of its 190 rows and declares no `weighting:` block.

### `sources.csv` — the name, and the `source` column it collides with

**Severity** low (nothing is wrong; a reader has to be told three times) · **Status** queued for 1.0 —
rename with the two-step, or decide explicitly to keep it

The file is a **licensing and attribution ledger**: one row per `(source, layer)`, carrying the terms,
the attribution text, `license_sha256`, and the three tri-state permission axes. It is the only file
the compile licence gate reads. Nothing in the name says any of that, and it collides twice over —
with the `source` *column*, which in `resolution.csv`/`frequencies.csv`/`gene_metrics.csv`/
`literature.csv` means "which link answered" (the overload RM33 already had to split, adding
`authority` so the compiler had something to join on), and with the ordinary English sense in which
`studies.csv` and `literature.csv` are also "sources". SCHEMAS.md now carries a three-row table
disambiguating them, which is the tell: a name needing a table is a name doing no work.

**The input half is done — [RM51](history/ROADMAP_HISTORY_PRE_0_6.md#rm51--licensingcsv-land-the-better-name-in-a-minor-so-the-major-only-has-to-remove)
shipped in 0.6.0**: `licensing.csv` is an accepted spelling, `sources.csv` is deprecated (warn-only,
read exactly as before), and four reference examples already carry the new name. Its ledger line is in
[RM52](ROADMAP_1_0.md#rm52--10-ships-an-upgrade-procedure-or-10-does-not-ship). What stays here is the half that
genuinely breaks a reader: `sources.parquet`
is in `_OUTPUT_FILES` and therefore inside `artifact.digest`, and consumers read it by name;
`manifest.sources` is a published key. Renaming either is a **removal**, so both are major-only. The old
CSV spelling retires on the amended cadence (Principle 3, 0.6 amendment): **deprecated in the 0.6 minor
that adds the alias, removed at 1.0** — deprecation is warn-only and needs no major, and an author
carrying `sources.csv` can act on it the day they read the warning, which is the condition that makes a
minor the right place for it.

**Disposition:** at 1.0, rename `sources.parquet` → `licensing.parquet` and the `manifest.sources`
block → `manifest.licensing`, and drop the `sources.csv` spelling deprecated in 0.6 — with the upgrade
line RM52 makes mandatory, which here is a file rename and a recompile.
**`licensing.csv` is the recommendation**: it names what the file is *for*
and what the gate reads it for, and it cannot be confused with a `source` cell. `data_sources.csv` is
the conservative alternative (a smaller change in meaning, but it keeps the collision with the column
and only lengthens it). `provenance.csv` is out — it collides with `manifest.provenance`, which is a
different thing — and `attribution.csv` is out because it undersells the half that refuses a compile.
Renaming the *column* is a separate and larger question and is **not** proposed here: `SourceRow.source`
is inside its own fact set, so it is the row's key, and every other table's `source` already means what
RM33 settled it to mean.

Note what this does **not** unblock: the file's shape is already right. A rename is legibility only,
which is exactly why it waits for a major rather than justifying one.

### `fetched_at` — the column says *fetch*, the value means *write*

**Severity** low (nothing has broken; the name mis-describes what is in the cell) · **Status** queued
for 1.0 — **bundle with the `sources.parquet` rename above, or decline explicitly**

Seven sidecar models carry `fetched_at` — `ResolutionRow`, `FrequencyRow`, `GeneMetricsRow`,
`LiteratureRow`, `GeneValidityRow`, `ClinicalAssertionRow`, `SourceRow`. The name says the row records
when a source was fetched. It does not. Its own field description has to correct it in prose —
*"records when this row was last written by a pass, not when the source published anything"* — and a
description that opens by contradicting its field name is the tell, the same one the `sources.csv`
entry above is built on.

**What the value actually is, measured rather than argued.** Every sidecar merge is never-clobber, so
an already-recorded row wins and its stamp is never rewritten. `record_source_terms` run twice against
one spec directory leaves the file **byte-identical**; only deleting the sidecar re-stamps
(`2026-08-16T02:02:24Z` → `…02:02:27Z`, with `source_signature` unchanged across all three states).
So on an ordinary re-run — including one that really did go and ask the source — the column records no
fetch whatever. It records **when this row's facts were first set**. That is a useful thing to have and
a reasonable thing to publish; it is simply not what it is called. Established independently at
[S7](history/CONSUMER_SUGGESTIONS_HISTORY_PRE_0_6.md#s7--sourcescsv-stamps-fetched_at-into-the-digest-so-a-rebuild-is-never-reproducible),
which probed the same `setdefault` and answered the *behaviour* question; the naming question was never
put.

**Be honest about the evidence: no incident is attributable to the name.** S7's proximate cause was
SCHEMAS.md calling `artifact_digest` the "content identity", and it was fixed there. Nothing has
misread `fetched_at` itself. That is exactly why this is low severity and why it does **not** justify a
major on its own — and why the disposition below is *ride along*, not *schedule*.

**What it costs, checked.** `fetched_at` is outside all seven fact sets (verified against
`RESOLUTION_FACT_FIELDS` and its six siblings), so **no signature moves** — not `content_signature`, not
any `*_signature`. It is a column in six parquets (`resolution.csv` alone has none by design), so
**`artifact.digest` moves on every module carrying a sidecar**. Blast radius at 0.6: 36 occurrences in
`schema/src`, 5 in `compiler/src`, 34 in `enricher/src`, 51 across the suites, and 27 reference-example
files.

**The rename obliges one semantic decision, and it is the substance of the item.** Two writers rewrite a
recorded row without touching the stamp: `licensing.withdraw_stale_dataset` blanks `dataset`, and
`provenance.stamp_draft_digest` re-labels `draft_digest`. Under `fetched_at` that silence is plainly
correct — nothing was fetched. Under `updated_at` the row was *updated* and the stamp did not move,
which is a new small untruth. **Recommendation: leave both silent and say so in the description** — the
value dates the row's **facts**, and a provenance-column rewrite is not a new fact. That reading is also
what keeps the delete-and-re-derive drift check sharp (see
[MODULE_LIFECYCLE § 5.1](MODULE_LIFECYCLE.md#51-reading-a-digest-move--the-canary)): a stamp that moved
whenever any cell was rewritten would stop separating "these facts are from that moment" from "somebody
touched this row". If that reading is adopted, the honest name is arguably `recorded_at` rather than
`updated_at`, and the choice should be made deliberately rather than by reaching for the database
convention.

**No 0.x deprecation step, and the cadence's own condition is the reason.** Principle 3's 0.6 amendment
puts a deprecation in a minor **only where its audience can act on it**. Nobody authors this column —
all seven writers are machine passes — and an author *cannot* pre-emptively rename it, because
`extra="forbid"` rejects the unknown column. A 0.x warning would therefore be a finding no authored edit
can clear, which this project treats as a defect wherever else it appears (P5). So: a straight rename at
the major, mitigated on the input side rather than by a warning.

**Mitigation — accept the old spelling on read through the 1.x line.** The writer emits the new name; the
loader keeps accepting `fetched_at` as a deprecated input spelling, so a hand-maintained or downloaded
0.x sidecar keeps loading and the author-side upgrade route is *no action needed*. This is RM51's shape
one layer down, and it is what makes the ledger line below cheap.

**Why this is not the column rename the entry above declines.** That one refuses to touch
`SourceRow.source` because it "is inside its own fact set, so it is the row's key". `fetched_at` is
the exact opposite: outside every fact set, keyed by nothing, joined on by nothing, derived from by
nothing. The stated reason for declining there is the reason this one is cheap.

**Disposition:** rename at 1.0, **in the same change as `sources.parquet` → `licensing.parquet`**. That
item already moves `artifact.digest` on exactly the modules this one would, so bundling spends a cost
already being spent and the two share one upgrade line; taken alone this item would be a digest move for
legibility, which is not a trade worth making. Decide `updated_at` vs `recorded_at` when the semantic
question above is settled — the two names encode different answers to it. If the `sources.parquet`
rename is declined, decline this one with it.

### Deprecated flag/vocab aliases

**Severity** low · **Status** queued for 1.0 — collapse to the canonical vocab

Any transitional vocab kept for 0.x compat (e.g. the trimmed-vs-full `state` set).
**Disposition:** Collapse to the canonical vocab at 1.0.

### `ModuleManifest.authors: list[str]` + free-form `curator`

**Severity** medium · **Status** queued for 1.0 — fold into RM14's record

Flat and overloaded — no role (created/edited/audited), no kind (AI/human); `Defaults.curator`
smuggles kind via its `"ai-module-creator"` default. Superseded by the structured authorship
record (RM14) once it ships. **Disposition:** Keep both as derived projections through 0.x (P8);
at 1.0 fold `authors` into the structured record and drop the kind-smuggling `curator` default.

### `StudyRow.pmid` required + PMID-shaped

**Severity** medium · **Status** queued for 1.0 — a requiredness demotion

Mandatory `pmid` (must parse to a real PubMed id) rejects DOI-only provenance — preprints
(bioRxiv/medRxiv), books, theses, datasets. Demoting a required field is P8-forbidden in-major, so
adding optional `doi` (RM11) alone can't unblock it. **Disposition:** **doi-first at 1.0**: make
`pmid` optional/legacy and require **≥1 of `{doi, pmid}`** (every citation has a stable id, not
necessarily a PMID; the reverse holds). Requiredness change → major-only. **Pairs with RM50**, which
shipped the PMCID axis in 0.6 and left the `LiteratureRow` key question open (its *re-key on a general
citation id* option), so **this entry now carries both questions**: what a *study row* may be authored
with, and what the pmid-keyed sidecar does with a row that has no PMID. Settle them in one release.

### Compiler `ensembl_cache` deprecated shim

**Severity** low · **Status** queued for 1.0 — remove the parameter

0.5 already moved the whole DuckDB resolver + cache-location into `just-dna-enricher` and dropped
`duckdb`/`platformdirs`/`python-dotenv` from the compiler (it is now pure-Python; resolution is
the `resolution.csv` table). What remains is the `compile_module(ensembl_cache=…)` **surface**,
kept as a deprecated shim that emits `DeprecationWarning` and routes to the enricher via a guarded
import. **Disposition:** Remove the `ensembl_cache`/`resolve_with_ensembl` params outright at 1.0
(internal call, not the wire/artifact contract, so additive-within-major does not protect it).

### Coordinate-first identity (option C)

**Severity** — · **Status** ✅ resolved in 0.5 by VRS — kept for traceability

The objection was that a coordinate key is *build-baked*. A **VRS allele id is not**: it names its
reference sequence by refget accession, so it satisfies RM15's own reconsideration condition.
`variant_key` now derives from the VA for a resolved substitution; rsid-keyed, position-only,
indel and multi-allelic rows keep their previous keys. **Disposition:** **Done, in 0.5.0's
pre-publication window** — an identity-semantics change is major-only because `variant_key` sits
in `artifact.digest`, and that gate is *publication*, not the version number: 0.4 is the published
line and 0.5.0 never shipped, so it rode the same one-time re-baseline as the alt-carrying key. No
published artifact moved.


## Parking conditions (the gate audit)

A deferred item states what would unpark it. **A gate is only honest when the thing that satisfies it
can exist while the item is still parked** — and the failure mode this tracker exists for is the gate
that cannot: one whose only possible satisfier is a tool built against the very table the item is
refusing to build. Read narrowly, such an item is not deferred, it is closed, and nothing in the
entry says so.

**The rule, for whoever files the next parked item.** Write the gate, then ask *who or what satisfies
this, and can they exist today?* If the answer names something downstream of the unbuilt thing, the
gate is circular and the entry needs a different one — usually the **shape** question hiding behind
the demand question, which is answerable now.

**Swept 2026-09-13** across [ROADMAP.md](ROADMAP.md), [ROADMAP_0_8.md](history/ROADMAP_0_8.md) and
[ROADMAP_1_0.md](ROADMAP_1_0.md), prompted by the maintainer after
[RM16](#rm16--authored-prs-weights-a-scoring-file-not-a-manifest) was caught. Every
item carrying a parked-on / would-unpark clause was checked. **One circular, one marginal, one
possibly already satisfied, and the rest sound** — the sweep's value is mostly the eight it cleared.

**Re-sized 2026-11-05, after the 0.8.0 cut (the pm).** 22 items were parked out of [ROADMAP_0_9.md](history/ROADMAP_0_9.md) into Active items. The 15 rows from RM261 down are new. RM16, RM23, RM28, RM68, RM122, RM164 and RM238 already had rows here; their verdicts stand, and their entries now live in this file.

**Re-sized 2026-11-16 (the pm), for smaller minors ([desk #326](https://github.com/winternewt/desk/issues/326)).** RM430 and RM431 left this table for 0.9's scope, where their gate, the maintainer naming remote reads a zone, was met on desk #261. Seven items were parked out of [ROADMAP_0_9.md](history/ROADMAP_0_9.md); their six rows (RM345 and RM286 share one), and one for RM412's parked probe, sit above the 1.0 queue's row, all judged Sound.

| Item | Gate as written | Verdict |
|---|---|---|
| **RM16** — authored PRS weights | "a real consumer" — one that combines authored weights into a score | **Circular.** No such consumer can exist before the table does. Re-parked on *shape* 2026-09-13. **Restated 2026-11-05 by the pm** as the shape question, which needs nothing built: **Sound** now. |
| **RM28** tail — the two remaining cofactor classes (ancestry, family structure) | "Neither is built until a real module needs it" | **Marginally circular**, the same family. A module cannot *need* a cofactor class it has no way to express, so read strictly nothing satisfies this. It survives on the looser reading — an author saying *"I want to write this and cannot"* — which is what the clause should say. Low stakes: both classes are on-demand-only and shapeless by design. |
| **RM122** — the measure lookup as a public function | "what it waits on is a caller, not a decision" | **Sound but possibly already met, and nobody has checked.** The rule is normative prose in SCHEMAS.md today, so a consumer can implement it without the function — which means callers may already exist and be silently disagreeing, which is the exact failure the item predicts. **Ask `just-dna-lite` whether it implements the measure lookup** before treating this as waiting. |
| **RM238** — per-tissue eQTL | "reopen this with a consumer, never with an argument" | **Sound.** Somebody can need a per-tissue eQTL answer without our table existing; they would be asking for the data. |
| **RM164** — `heteroplasmy.csv` with no source | "Reopen it with a source, never with an argument" | **Sound, and the cleanest of the set** — a gate on a measured fact about the world, independent of anything here. |
| **RM28** — the predicate half | parked on a corpus | **Sound.** A corpus is counted off other people's published data; it has three entries and none of them needed us to ship anything. |
| **RM23** — predictor scores | "the acquisition measurement done, and a decision on per-transcript grain" | **Sound.** Both are actions available today; the item is unstarted, not blocked. |
| **RM68** — a drafting provider off GRCh38 | "an author with a non-GRCh38 module saying which outcome they wanted" | **Sound.** Such modules exist — `reference_examples/grch37_build` is one. |
| **RM279** — a `conclusion` checked against its own row (filed 2026-09-27) | a measured precision for the locus-restricted rule | **Sound, and met on 2026-09-28**: 10 of 10 real over 653,706 rows, shipped as a hint. |
| **RM309** — a `state` its own conclusion negates (filed 2026-09-28) | a hand-judged precision over the reporter's six curated modules and the registry corpus | **Sound.** The corpus and the rule both exist today, and RM279 met the same gate the day this was filed. |
| **RM388** — placement readers bypass `usable_loci` (parked 2026-11-05) | a real table reaching compile with a row off the module's build or a `not_found` row with coordinates | **Sound.** Anyone who hand-writes or merges a `resolution.csv` can produce one today; nothing needs the fix to exist first. |
| **RM390** — the enricher does not say what compile will refuse (parked 2026-11-05) | an author reporting an `enrich` that passed and a `compile --strict` that refused | **Sound.** The refusal already fires at compile, so the report can come in through `Sn` today. |
| **RM261** — strip comments from the enricher wheel (parked 2026-11-05) | the wheel's size becomes a reported problem, or the packaging is reworked | **Sound.** Anyone installing the wheel can report its size today. |
| **RM248** — a declarative report schema (parked 2026-11-05) | a consumer asks for a report a module cannot declare | **Sound.** The renderer holding the problem (just-dna-lite) exists; it would describe a report, not our schema. |
| **RM181** — a moved digest says nothing about what moved (parked 2026-11-05) | a consumer reports a moved `artifact.digest` the signatures could not explain, or the 1.0 hash-family review | **Sound.** Digests move today. |
| **RM188** — the competitor survey (parked 2026-11-05) | the maintainer names competitor parity as a minor's zone | **Sound, and not this kind of gate.** A decision, available any day. |
| **RM237** — a recurrent-CNV region has nowhere to be written (parked 2026-11-05) | an author wants to write a recurrent-CNV region and cannot | **Sound on the looser reading**, as RM28's tail: an author saying *"I want to write this and cannot"*. |
| **RM240** — the ClawBio nutrition panel in the corpus (parked 2026-11-05) | the corpus is asked for a nutrigenomics example, or RM188 unparks | **Sound.** The translation is already run. |
| **RM281** — `clinicalVariants.zip` unread (parked 2026-11-05) | an author needs a row that archive carries and `summaryAnnotations.zip` does not | **Sound.** Both archives are public today. |
| **RM282** — the PGx lane has one licence class (parked 2026-11-05) | someone runs the source survey its entry describes | **Sound.** The survey needs nothing built. |
| **RM284** — no run-level place for a skip in `verification.json` (parked 2026-11-05) | a reader needs to know, from `verification.json` alone, that a run could not reach a source | **Sound.** Skips happen today. |
| **RM287** — ClinGen dosage has no snapshot lane (parked 2026-11-05) | an offline deployment reports a dosage pass that never ran | **Sound.** `skipped_offline` already says so in every offline run. |
| **RM296** — a PRS has no condition → conclusion table (parked 2026-11-05) | an author writes a PRS module that needs a score → conclusion band | **Sound.** The author holds the problem; `pgs.csv` exists. |
| **RM298** — no per-row ClinPGx provenance on `pharm_variants.csv` (parked 2026-11-05) | the currency check withholds on a real mixed module whose operator needed the answer | **Sound.** RM297's warning fires today. |
| **RM306** — no exon structure in the tier (parked 2026-11-05) | a real module's AlphaGenome rows need an exon-level gene attribution | **Sound.** The AlphaGenome lane ships. |
| **RM405** — the offline floor is four unindexed snapshot queries (parked 2026-11-07) | a consumer reports offline enrichment time as a problem, or the snapshot builder offers an rsID-sorted layout | **Sound.** The `Sn` inbox is open, and the layout is another repository's to offer. |
| **RM406** — dbSNP witnesses only REST's subjects (parked 2026-11-07) | RM398's build counts dbSNP-versus-snapshot disagreements on the registry's replay, or a consumer reports a misplacement outside REST's subjects | **Sound.** RM398 is the next patch and its build step produces the count; the `Sn` inbox is S117's and S132's channel. |
| **RM424** — a verification record carries no binding of its own (parked 2026-11-09) | a reader asks which checks are current without re-running them, or wants the history RM423 drops | **Sound.** Readers of `verification.json` exist today, and S139's reporter already proposes approximating the first from `checked_at`. |
| **RM429** — `GwasResult` carries no count of page-size refusals (parked 2026-11-11) | a run that reports a counted refusal, or a consumer that cannot inject its own `GwasCatalogClient` | **Sound.** The client counts refusals today, and the Catalog can lower its ceiling at any time. |
| **RM302** — one `conclusion` for every register (parked 2026-11-16) | a consumer's report asks for the authored wording of a second register, or an author writes two registers into one `conclusion` | **Sound.** A report already shows one conclusion in a table, a card and an explanatory mode (the entry's motivating case), so a consumer can ask without the columns existing. |
| **RM350** — HLA names checked for grammar only (parked 2026-11-16) | an HLA name in a module that IPD-IMGT/HLA never assigned, reported | **Sound.** A module can carry such a name now; RM334's grammar check passes it. The licence probe needs nothing built. |
| **RM294** — STRchive's grade has no place (parked 2026-11-16) | a request for the source's grade beside the tier, or a Refuted locus in a published module | **Sound.** Both can happen with today's tables. |
| **RM345** + **RM286** — licence shapes `SourceRow` cannot state (parked 2026-11-16) | a gate deciding a real module's licence wrong, or the registry asking for a shape as data | **Sound.** Modules drafting from AlphaGenome, Open Targets and PharmVar exist or can be written today. |
| **RM358** — a DOI-only citation is never pinned (parked 2026-11-16) | a `pmid=NONE` citation a downstream check needs pinned, or a bioRxiv full text an author cannot reach | **Sound.** Both occur with today's literature tools. |
| **RM360** — four longevitymap v2 rows without a shape (parked 2026-11-16) | the next v2 version, or another module, needs one of the four rows | **Sound.** An author meets the gap while writing, before any column exists. |
| **RM412** half 1's per-lane release probe (parked 2026-11-16) | an operator reports a rebuild that downloaded a source only to learn nothing had changed | **Sound.** Every rebuild today downloads first; an operator can meet this before the probe exists. |
| **RM450** — a snapshot pull takes no lock (parked 2026-11-18) | a pull seen to leave a wrong file or record, or a host that runs two pulls into one cache | **Sound.** Either can happen while it is parked; nothing needs the lock to exist first. |
| **RM15** / **RM69** / **RM52** and the 1.0 queue | a major-version bump | **Sound, and not this kind of gate.** A release boundary is a schedule, not a satisfier. |
| **RM457** — a public read of a lead parquet's row grain | a second consumer maps the grain by hand, or asks for the read | **Sound.** A consumer can meet the gap with the read unbuilt; just-dna-lite did (S159). Parked 2026-11-26. |
| **RM483** — no lane places the GRCh38 FASTA (parked 2026-11-28) | a host asks for it, or a second host provisions one by hand | **Sound.** Both happen with the lane unbuilt; the registry already provisions its own. |
| **RM484** — `draft-panel` cannot write the merged block in place (parked 2026-11-28) | an author asks to edit it in place, or reports a lost paste | **Sound.** An author meets the paste today. |
| **RM497** — a scale label for `weight` where one module mixes two | a module authors `weight` on two scales, or its author asks to | **Sound.** A module can mix scales and say so in `weighting.note` with the label unbuilt; just-dna-curation's coronary module did (S176) before withdrawing it (S177). Parked 2026-12-06. |
| **RM510** — a FASTA read discarded when its proxy was rebuilt mid-run | a run reports it, or the roadmap is empty | **Sound.** A run can meet it with the fix unbuilt; nothing has yet. Parked 2026-12-10. |
| **RM530** — an empty SPDI writes a dbSNP row with no alleles | eutils serves a build newer than the lane and re-supported ids show the split, a real run writes such a row, or the roadmap is empty | **Sound.** NCBI publishing a new build and a run meeting the arm both happen with the fix unbuilt. Parked 2026-12-12. |
| **RM568** — an analytic mean and SD for a score weighting two alleles at one site (parked 2026-12-15) | a consumer shows a multi-allelic Catalog score against a reference distribution | **Sound.** Such scores already bind (RM553), so a consumer can meet it with the fix unbuilt. |

**What the sweep did not find, stated so it is not re-run for a while.** No gate anywhere is parked on
a *consumer report that would have to describe the unbuilt thing* — the `Sn` inbox is a channel
consumers can use before we build anything, and every item that names it is asking for a report about
a problem, never about a solution. That is the structural reason only RM16 failed: it is the one entry
whose gate named the *user of the output* rather than the *holder of the problem*.

## Audit findings parked without a number (until a real run meets them)

The maintainer's rule (2026-11-05): "judge how frequently would any bug would realistically fire. For once per known universe
scenario defer to 'when roadmap is empty/someone steps on this defect'." The findings below were confirmed by a pre-cut audit, but no
real run or example has hit them. Each gets an `RMn` only when it **unparks**: a run, a consumer or a test meets it, a scope the
maintainer highlights touches it, or the roadmap is empty. One line each, so the finding is not re-reported as new.

**Audit round 3 of 0.8 (2026-11-05, at `64c835b9`)**, sized by the pm:

- **A client built in a function and never closed**: `clinvar_gkm.py` `lane_currency`, `caches.py`, `clinvar_gkm_build.py`,
  `cli/clinvar_gkm_commands.py`, `currency.py` (two sites). Nothing leaks past a short process. The guard in `test_cli_surface.py`
  skips a function with no `close()` at all. Unparks when a long-lived process (a server) holds the enricher.
- **The S85 warning "recorded as unresolved" fires for an rsID+coordinate pair** (written `authored`/`resolved`; since 0.7) and for an
  rsID-only subject whose placement `--rederive` carries (RM382). Wrong words on a correct table. Unparks on a report of it.
- **RM391's test fence lets a loopback `HTTPS_PROXY` through.** No proxy is set on any machine that runs the suite. Unparks when one is.
- **A ClinVar witness on another contig reads `unplaced`** (`placement.py` `events.counterparts` needs the same contig). Measured: 0 of
  145 corpus rows. Unparks on the first real one.
- **`test_acmg.py` depends on the working directory** (fails from `enricher/`). Since 0.7. Unparks when the suite runs per package.
- **Europe PMC's two DOI lookups raise the outage type on a 410** (`pmids_for_doi`, `record_for_doi`); the recorded reason is still
  `retired`, so only the type is wrong. RM361's guard checks the module, not each method. Unparks when a caller catches by type.
- **`net.py`'s retired-endpoint message advises "upgrade just-dna-enricher"** even when the operator chose the release or URL
  (RM361's amendment, 0.8). Rare; the advice is wrong only for a hand-picked release. Unparks on a report of it.
- **Two leftover import guards for a core dependency** in `download.py`. Dead code, no effect.
- **A malformed legacy `rows` scalar rides along as an extra** in `snapshot.py` (RM303). No instance.
- **STRchive's snapshot has no prefix and no pull record** (`SNAPSHOT_FILE_GLOBS` has no `strchive`). Unparks when STRchive is pulled
  through the shared path.

## Reserved namespace

Because backward-compat makes column names and vocabularies **permanent within a major** (CONSTITUTION
Principle 5), a name expected to become a real **module column** later is reserved against the one-way
door and **must not** be claimed early or smuggled in as `flags`. This list is *only* for genuine
anticipated module-side axes — it is **not** a catalogue of names that "may not appear" (that space is
unbounded and pointless to enumerate; barring `caller` would be as arbitrary as barring `pasta_recipe`).
Audit every new name against this list before adding it.

**Enforced now** (the live set is `just_dna_format.vocab.RESERVED_NAMES_0_4`). Every authored model
inherits `AuthoredModel`, which sets `extra="forbid"` (rejects *any* unknown column) **and** runs the
`reject_reserved` before-validator, so a reserved name fails with a *specific* diagnosis — what it is
reserved for + that a release may claim it (`vocab.RESERVED_NAME_REASONS`) — while a random/misspelled
column gets the generic "extra inputs not permitted":
- **`reference_db`** — a module-side hint naming *which* reference database the app should join this
  annotation against when several exist (implicit Ensembl for variants / ClinVar for `clin_sig` today;
  a module may pin it, e.g. a specific PharmVar release). Annotation-side addressing, a real future axis.
- **`callable_element`** / **`quality_element`** — added in 0.6 by RM54, which built `source_element` on
  the binning tables and deliberately did not build these two companions on `VariantRow`'s pointers: no
  module points `callable_from` or `quality_from` at a multi-valued field, and an authored column is
  full cost. They are reserved rather than merely absent because the symmetry makes them guessable — an
  author reasoning "if `source_field` has one, `callable_from` must too" should hear what the name is
  held for, not the generic stray-column message.
*(**`tradeoff` was reserved here from 2026-11-03 and MOVED on 2026-11-04 on `0.8`**
([RM327](ROADMAP_HISTORY.md#rm327--pleiotropy-has-no-per-trait-row-so-a-trade-off-can-only-be-prose-and-tradeoff-is-computed-rather-than-authored)): the verdict that an allele is `protective` on one trait and
`risk` on another, which the maintainer decided is **computed**, never authored. Since the compile writes
it on `meta_resolved.parquet` it sits in `vocab.MISPLACED_COLUMN_REASONS`, the map for a column real on a
generated table, and an authored `tradeoff` is still refused, with that reason.)*

*(**`callable_from` was reserved here through 0.4 and is now BUILT** as a `VariantRow` column in 0.5
(RM6). A built name must leave this list: `reject_reserved` refuses a reserved column at author time,
so leaving it would make the very column the release added unwritable.)*

*(`caller` / `caller_version` were reserved through the 0.4 draft as a "provenance triple" (round-2 Q2)
but are **dropped**: they name which tool produced a *call* — a consumer-side measurement, never module
annotation — so there is no future module axis to hold, and barring the bare name is arbitrary. A
consumer records them on its own call data; a module never carries them, and `extra="forbid"` rejects
them like any stray column. `reference_db` stayed because it has a real annotation-side meaning above,
not the caller-provenance one it was first reserved under.)*

**Planned future annotation axes** (documented intentions, **not yet in the enforced set** above — they
are rejected generically by `extra="forbid"` today, and get a slot + a specific diagnosis only when a
release actually commits to building them):
- **`consequence`** — VEP molecular consequence (Sequence-Ontology term, e.g. `missense_variant`).
  Distinct from `direction` (phenotypic) and `clin_sig` (clinical). **Never repurpose the bare word
  `effect`** for it.
- **`impact`** — VEP impact `{HIGH, MODERATE, LOW, MODIFIER}`, derived from `consequence`.
*(**Built in 0.8 as a table, not a column** (RM236): `consequences.csv` → `ConsequenceRow`, one row per
`(variant_key, transcript)`, carrying `impact` (closed, the four classes) and the consequence as Sequence
Ontology accessions in `consequence_so_ids`, the frequency precedence again: a consequence is per
transcript, and a column on the variant row would have to pick one. The bare name `consequence` stays
held for a term label (`missense_variant`), which a mapping from the accessions would fill.)*
*(**`allele_frequency`** + **`af_population`** were listed here and are now **built in 0.5 as a
table, not a column** — `frequencies.csv` → `FrequencyRow`, one row per (allele, ancestry group).
A column pair could carry one number for one population; frequency is inherently per-group, and
flattening it onto the variant row would smear two axes together. So the planned axes are retired
rather than shipped. Gene-level constraint arrived beside it as `gene_metrics.csv`. See
[SCHEMAS.md](SCHEMAS.md) and [USE_CASES.md §6](USE_CASES.md).)*

*(`doi`, `provenance_quote`, and `provenance_regex` were reserved here for RM11/RM12 and are now **built**
as optional `StudyRow` columns in 0.4 — so they are absent from this list. The **doi-first** flip that
relaxes the mandatory `pmid` remains a 1.0 item; see the 1.0-cleanup tracker.)*

*(The ploidy / non-SNV quantities that were reserved through 0.3 — `allele_fraction` / heteroplasmy,
`repeat_count` + `repeat_unit`, copy-number dosage — are **built** as the 0.4 binning primitive; the
`hemizygous` genotype case ships via the widened single-allele genotype. Symbolic/structural alleles
remain open as RM5.)*


# The idea-book

## Freeform suggestions — the 0.5 idea-book

The consumer's grounded 0.5 ideas (kept inside the one constraint: **VCF-based, possibly augmented on
top**) came from the round-2 thread, retired on 2026-08-18 with its per-item disposition recorded in
[history/CONSUMER_SUGGESTIONS_HISTORY_PRE_0_6.md](history/CONSUMER_SUGGESTIONS_HISTORY_PRE_0_6.md) and
its prose in git at `635da8c`; each idea was run through the what-blocks lens in
[USE_CASES.md](USE_CASES.md) §1. Standing dispositions:

- **3a — module declares where its measurement lives in a VCF.** ✅ Taken early: `source_field` shipped
  in 0.4 (an optional, `|`-alternatable field-name token on every binning table — a *declarative
  pointer, not an expression*, inside Principle 1), and **qualified with its namespace since 0.6**
  (RM53). The "zero glue" claim as first written was **falsified by the schema it described, and the
  prose knew something the data model did not**: it spells the pair `INFO/RU` and `FORMAT/REPCN` with
  the namespaces attached, which is how a VCF user writes them and how the *reader* of this line
  understood it — while the column accepted a bare token only, so `RU` and `REPCN` reached a consumer
  with the half that disambiguates them stripped off. 0.6 accepts the qualified form, warns on a bare
  key that INFO and FORMAT both define, and adds `source_element` for the second half the claim also
  assumed away: `REPCN` carries **both** repeat alleles, and the clinical rule for a dominant expansion
  is *the larger*, which no pointer could previously say.
- **3b — modules as a deterministic verification harness** (run a panel against N VCFs, emit a
  byte-diffable report-card). **The strongest idea, and it needs *nothing* from the format:** a panel
  is already a module, `source_field` names the field to read, `artifact.digest` makes the before/after
  diff trustworthy, and the mandatory `unresolved`/callability contract stops a no-call masquerading as
  a mismatch. It is a **consumer** feature (`just-dna-lite`); the format only supplies properties it
  already froze. Recorded as an *enabled* use case, not a gap.
- **3c — augmented-VCF as the landing pad** for cracked short-read loci (a synthetic `<STR>` record with
  `INFO/RU` + `FORMAT/REPCN` + custom evidence fields, consumed through the same `source_field=REPCN`
  path). Endorsed as the interface — the format binds to the VCF, it does not reinvent it. Consuming the
  *symbolic* alleles themselves is RM5.
- **3d — smaller VCF-native ideas:** callability three-state → RM6; phasing-aware panels → already
  expressible (the `phased` flag + VCF `PS`/`HP`); trio/de-novo assertion → RM10.

### Parked in 0.5 (recorded so they are not re-proposed as if new)

- **Enricher co-authoring** (permission-gated writes to *authored* files, not just sidecars). Attractive
  — it would let a stale rsID or a missing DOI be fixed where it actually lives instead of only being
  reported — and deliberately **not** taken, for a reason stronger than tidiness: `content_signature`
  is *defined* as pre-resolution and reference-independent ("computed from the rows before resolution,
  so recompiling against a different/complete reference does not change it"). If a network fetch could
  edit `variants.csv`, the content-dedup identity would become network-dependent and that documented
  property would simply be false. A secondary problem: `authorship` records who wrote the module, and
  an enricher that edits rows either falsifies that record or must add itself as an `ai`/`agent`
  contribution — coherent, but a much larger design than it first looks. Revisit only with both
  answered.

  **The drafting helper is not this item, and the line between them is one word: *mutate*.** The 0.5
  helper appends rows a source publishes into an authored CSV; it never rewrites a cell that is already
  there. Appending happens at authoring time and leaves `content_signature` a function of the authored
  bytes exactly as before — the property that would break is the one where a *fetch* changes the meaning
  of rows the author already wrote. So a row whose natural key is already present is **reported, never
  overwritten** (drift on existing rows is the cross-check pass's job, `pgx.enrich_pgx`), and the helper
  stamps no `authorship`: it transcribes a published table, and the human owns the module. Dedup keys on
  the compiler's own `_TABLE_DUPE_KEYS`, so an append can never produce a row the compiler would then
  reject as a duplicate, and rows are appended **at the end** — authored row order is preserved through
  compile → reverse → recompile, so re-sorting an existing file would move a compiled module's digest.

  **This bullet is a refused mechanism, never a home for a defect** (added 2026-09-27, after the
  postmortem of that day). Most documents cite it for what it is: the reason a repair that would
  rewrite an authored cell is refused. One used it as a home. RM31's genotype-frame residual pointed
  here, and that defect went unowned for 55 days. Its consumer workaround is now in CONSUMING.md's
  indel warning, and the artifact-side answer is RM270. A defect that needs an authored cell rewritten
  gets its own `RMn`, and names this bullet only as the repair it cannot use.

- **Escalating the ClinVar `clin_sig` cross-check when the disagreement is with an expert panel.**
  Tempting, because a VCEP or practice-guideline assertion genuinely is a different kind of claim from a
  one-star submitter's, and the snapshot already carries `review_status`/`review_stars` to tell them
  apart. Not taken: this is the one check that warns in **both** modes on purpose, because failing a
  compile over a clinical disagreement makes the format arbitrate a clinical dispute, which the
  data-agnostic charter forbids — and a curator who has read the primary literature and disagrees with a
  submission is doing their job. The tier is already *surfaced* (`clinical.ClinSigFinding.confidence`
  puts it in the message), and persisting it as queryable data is RM25. Surface it, let the consumer
  route on it, do not decide for them.

- **An offline allele-frequency snapshot.** The obvious symmetry with the ClinVar and gene-constraint
  snapshots, and it does not work: gnomAD v4.1's sites VCFs are **58 GB** (exomes) and **742 GB**
  (genomes), so there is no slice to ship at any useful coverage. Frequency is therefore the first and
  only **online-only** link in the chain. This is not a reproducibility hole — once `frequencies.csv` is
  written it *is* the pin, and every later compile reads it offline and deterministically. Revisit only
  if gnomAD publishes a small pre-aggregated frequency release.
- **HGVS string generation** (`c.`/`p.` notation). `ga4gh.vrs`'s extras pull `hgvs` transitively, so it
  would be *available* — but HGVS generation is its own feature with its own argument (which transcript,
  which reference, how to present ambiguity), and taking a dependency for indel normalization does not
  commit to shipping it. Deferred as a feature, not blocked by tooling.
- **Multi-build VRS minting.** A second refget table beside `REFGET_GRCh38`; the remaining half of RM15.
- ~~**dbSNP obsolescence / merge checking**~~ — **built in 0.5** as `identifiers.check_rsids`, wired
  into `enrich()` behind `--verify-rsids`. Two corrections to what this entry used to claim, both found
  by probing: it is **not** "detectable two ways" — Ensembl REST resolves *some* merges (`rs77121243` →
  `rs334`) and returns **HTTP 400** on others (`rs3216883`, which dbSNP correctly reports as merged into
  `rs3051860`), so Ensembl alone would misclassify a merged rsID as unresolvable. **NCBI `esummary
  db=snp` is the oracle**, batched and authoritative. See *the stale-identifier collision* below for
  what is done with the answer.
- **Sex-stratified frequency counts.** gnomAD serves `nfe_XX`/`XY`; sex is a second axis, and folding it
  into `population` would be the `state`-overloading mistake again. A future `sex` column on
  `FrequencyRow` is the additive shape if it is ever wanted.
- **`google-re2` for `provenance_regex` matching** (candidate, only if the current bound proves
  insufficient). The enricher matches `provenance_regex` against fulltext with stdlib `re` inside a
  killable child process (`literature.regex_matches`). That is a *bound*, not a linear-time guarantee,
  and the honest reason it is enough today is that the threat model here is a curator writing a slow
  pattern by accident — the pattern comes from the module being enriched and the document from a public
  archive, on the author's own machine, not an attacker meeting an arbitrary document.

  **The reason not to switch pre-emptively is capability, not cost.** Real fulltext has periodic
  structure — repeated section headers, boilerplate, tabular runs — and pinning a quote inside it often
  needs a **lookahead or lookbehind**. RE2 does not support either, so adopting it would narrow the
  pattern language the format offers authors, in exchange for a guarantee the subprocess already
  approximates. Revisit if `re` exhibits problems the process bound does not contain (a pattern that
  wedges a worker often enough to matter, or memory blow-up rather than time). If it happens, the shape
  is: keep `re` as the default, add `google-re2` as an optional accelerator, and record which engine
  ran — never silently change which patterns match.
- **Fulltext beyond the open-access subset** (candidate, cost-driven). OpenAlex and Unpaywall can point
  at a green-OA repository copy for some closed articles. Probed and *not* taken: the closed paper
  tested (`10.1038/s41580-019-0134-2`) has `is_oa: false` with no location at all, and the copies that
  do exist are PDFs — which would mean a PDF-parsing dependency in the network tier for a partial
  improvement on a check that is already labelled partial. The **abstract fallback shipped instead**,
  which costs nothing (the abstract is already in the Europe PMC response the pass makes) and covers
  four of five non-OA papers. Revisit only if authors report quotes that live in the body of closed
  papers often enough to matter.
- ~~**Google Scholar for citation existence**~~ — **rejected, not deferred.** It publishes no API, and
  automated querying violates its terms of service and is IP-blocked in practice. Crossref (DOIs,
  including preprints/books/datasets) and PubMed (indexed literature) cover the same ground through
  supported interfaces.



### The stale-identifier collision (design note, 0.5)

An obsolete authored rsID forces a choice that Principle 7 and "keep the module current" pull opposite
ways on, and it is worth writing down before anyone implements the lookup.

`weights.parquet` carries **both** `variant_key` and `rsid`, and for an rsid-authored row both are the
authored label. Writing the *updated* label into the artifact is not a one-time digest move — it is an
**identity migration performed by a network lookup**: reverse would then emit the new rsID into
`variants.csv`, the next compile would key on it, and `variant_key` itself would change. The module's
identity would drift without any authored edit, and the round-trip would stop being a fixed point.

So the rule is the one every other check here follows: **report, never repair.** Severity follows the
mode — `best_effort` warns and compiles with the authored label (digest stable, round-trip intact),
`strict` **refuses**, on the grounds that an all-or-nothing artifact should not be built on an
identifier its own source has retired. Failing is the honest move because it pushes the fix to where it
belongs: an authored edit.

That last clause is now load-bearing rather than rhetorical, and it is what qualifies this check for a
mode ladder at all. This entry used to cite "the VRS-unverifiable decision" as its precedent; that
decision was reversed in 0.5 for the half of it where **no authored edit could clear the finding** (an
indel the compiler cannot recompute stays a warning in both modes), which is precisely the test this
item passes and that one did not. An obsolete rsID is a cell a human can rewrite.

Two refinements, both now settled by the 0.5 implementation:

- **Merged ≠ withdrawn — and withdrawn is not observable.** This entry used to say "probe the withdrawn
  shape before deciding", on the assumption that a withdrawn rsID deserved failing in both modes. The
  probe was done, and it dissolved the question rather than answering it: `rs11273140`, a genuinely
  *withdrawn* id, returns a response **byte-identical** to `rs2000000000`, which was never assigned —
  the same `error` string from `esummary`, the same `count=0` from `esearch`, the same Ensembl 400.
  Routes checked and rejected for separating them: `esearch` has no withdrawn filter (the phrase is not
  indexed), and `latest_release/misc/rs_unsupported_b157.txt` looks like a withdrawn registry but is a
  one-off build-157 ClinVar-parsing incident list that does not contain `rs11273140`. Separating them
  would need a historical dbSNP dump, not the live API. So the vocabulary is **`live|merged|absent`**,
  not `live|merged|withdrawn`, and `absent`'s *message* names both readings and asserts neither —
  because guessing "typo" sends an author to fix the wrong thing when the truth is that the variant
  itself was retracted. Severity is the same ladder for both (warn / fail in `strict`), not escalated
  beyond it, since `absent` has benign causes too (a very new rsID, or API lag).
- **The new columns are provenance, not facts.** `rsid_current` + `rsid_status` sit **outside**
  `RESOLUTION_FACT_FIELDS`, beside `rsid_alternates`. They describe time-varying *external* state;
  inside the fact set they would make `resolution_signature` change when dbSNP merges something, with
  no change to the module — the signature would stop being reproducible from the module's own content.
  (Shipped as specified, with a test that pins it.)

One consequence worth recording, since it was previously filed as a loose end: **`reverse_module` does
not carry these columns, and that is correct rather than a gap.** Reverse rebuilds `resolution.csv` from
`weights.parquet`, which by design holds no provenance — it already resets `source` to `reversed`,
`status` to `resolved` and blanks `fetched_at`. `rsid_alternates`/`rsid_current`/`rsid_status` are out
of the fact set *precisely* so they never reach the artifact, so the information does not exist for
reverse to emit; adding the column names would produce a permanently empty header. Recovering them
after a round-trip means re-running the enricher, which is where a statement about a reference at a
moment belongs. What reverse *does* now carry back correctly is the resolved **facts** and the authored
**shape** — see [COMPILER.md § Resolution](COMPILER.md) for the enumerated round-trip contract that
replaced the old "reverse emits position-only" rule.
*Addendum 2026-11-05 (RM380):* the decision stands and the rationale moved. The parquets now carry every
`ResolutionRow` column but a reasoned few on their resolution loci, `status` and `authority` among them,
so "holds no provenance" is no longer true; these three stay out as statements about dbSNP at a moment
(`parquets.RESOLUTION_LOCUS_NOT_WRITTEN`).

**The strategic reading:** this whole class of problem is *label drift*, and it exists only for
rsid-keyed rows. A coordinate-authored row keys on a VRS allele id, which is content-addressed and
cannot drift. The obsolescence check is therefore the standing cost of the rsID key, and the format
already offers the escape — author coordinates and carry the rsID as data (reverse already emits
coord-keyed rows as position-only). A strict failure is the nudge toward the drift-proof key.

## Freeform suggestions — the 0.6 idea-book

- ~~**IUPAC ambiguity codes in `ref`/`alts` — expand `Y` to `C,T`**~~ — **probed and rejected as
  specified; one small real defect survives it.**
  ([the code table](https://www.bioinformatics.org/sms/iupac.html): `R`=A/G, `Y`=C/T, `S`=G/C, `W`=A/T,
  `K`=G/T, `M`=A/C, `B`/`D`/`H`/`V` for the three-base sets, `N`=any, `.`/`-` a gap.) Recorded in full
  because the *reasons* it fails are reusable, and because the first draft of this entry asserted a
  premise nobody had checked.

  **The load-bearing premise has no instantiation.** The proposal rested on a code in an ALT column
  being a *compressed ALT set* — `Y` written once instead of `C,T`. Probed: **zero** occurrences of
  `R`/`Y`/`S`/`W`/`K`/`M`/`B`/`D`/`H`/`V` in REF or ALT across all **4,439,382** ClinVar GRCh38 records,
  and zero across all sixteen modules in this tree. Genuine ambiguity codes live in *sequence* contexts
  (consensus FASTA, array-manifest probes) and in *genotype* contexts (a Sanger heterozygote written
  `Y`) — the second of which is a **measurement**, so it is the consumer's by charter, and
  `AuthoredModel`'s genotype validator already refuses it with a clear message. Not one of them is a
  variant record's ALT. This is the "mechanically possible, never instantiated" anti-finding the
  dogfooding rule exists to catch, and the first draft of this entry walked straight into it.

  **The non-ACGT alleles that *are* real are `N`, and they are two different things, neither
  expandable.** 35 ClinVar records carry a single-base `A>N` — *the substituted base is unknown*, so
  expanding to `A,C,G,T` would assert four alleles ClinVar never stated. 633 more carry `N` **inside** a
  longer allele (`TAAAAAT…TTTGG` + `NNNNNNNNNN` + `AAAA…`) — unknown *interior* of a known-length
  insertion, not an ambiguity code at all, and 4¹⁰ expansions of nonsense. A rule keyed on "every
  character is a nucleotide or an IUPAC code" files the second as an ambiguity code, which is precisely
  the false claim `cpic.unusable_allele_reason` was already repaired to stop making about `DELTCT`.

  **And it is already solved, in the right place.** `clinvar_build` filters `^[ACGT]+$` on both alleles
  at the **snapshot builder** and counts what it skipped, so none of those 668 records ever reaches a
  drafted module. Skip-at-the-source-boundary is the pattern; it is implemented; for the only non-ACGT
  ALT that exists in real data it is the correct answer.

  **Both halves of the proposed repair were also wrong on their own terms**, and these are the parts to
  remember:

  * *"Normalize at the enricher boundary, like ClinGen's dosage codes."* The analogy does not hold.
    Those are decoded while **reading a source into rows the enricher authors**. An ambiguity code in
    `variants.csv` is **authored data**, where the enricher's standing rule is *report, never repair* —
    rewriting an authored value destroys the evidence of the upstream bug. The only legitimate site is a
    drafting provider at the moment of transcription, and every provider that meets one already refuses
    correctly.
  * *"Have the compiler reject the code by name."* Far larger than it sounds, and pointed the wrong way.
    **No nucleotide grammar exists on any of the eleven `ref`/`alt`/`alts` columns across six models** —
    `vocab.validate_allele` has **two** users, `HaplotypeRow.allele` and `VariantRow.effect_allele`
    (this said "exactly one" until 0.6; the count was wrong, the argument is not). Introducing one would reject
    `<DEL>` and `N` alongside `Y`, i.e. tighten the very field **RM5** exists to widen. It is also
    **Principle 3-illegal on the published line**: a module with `alts="Y"` *compiles today* under
    `best_effort` (the locus is dropped with a warning), so a grammar would stop an existing module
    validating. The first draft claimed such a module "is already broken by it" — checked, and false.

  **What survived was small, and it shipped.** `hosting_verdict("C/T", "T", "Y")` returns a confident
  **`False`**: a substitution locus has no spelling freedom, so a non-nucleotide alt reads as a positive
  contradiction. The author was told *their genotype does not fit their own locus* — true of the cell,
  false of the variant, and three steps from the actual mistake. A **diagnosis** defect rather than a
  grammar one, so fixing it needed no decision about what `Y` means:
  `alleles.non_nucleotide_reason`/`non_nucleotide_alleles` (format tier, the single definition
  `cpic.unusable_allele_reason` now delegates to) classify the offending allele, and both "cannot host"
  call sites say which of the two it is. Additive, digest-neutral, tightens nothing, orthogonal to RM5.
  The verdict itself is untouched — `False` was never the wrong answer, only the wrong explanation.


- **What an artifact should carry of the 0.3 axes — the residue of the `direction` report, and a 1.0
  question.** The documentation half shipped in 0.5.2: COMPILER.md's coverage row now names the tier
  each tick belongs to, and § Upgrade derivation says outright that `weights.parquet` carries the
  **authored** `direction` only, that an empty one on a legacy module is correct, and that a
  parquet-side consumer applies `derive.direction_from_state(state, weight)` itself. What is not
  settled is whether the artifact should ever carry the derived axes at all — a design question, not a
  version one: what bars it is that filling a blank asserts what no curator wrote. The candidate repairs
  and why each is wrong today —
  *populate at compile* asserts an axis no curator wrote (`state='significant'` has no direction, so
  one gets invented from the weight sign), *trim `state` to a derived mirror on load* is `upgraded()`,
  which belongs to the publisher's `needs_upgrade` flow rather than to the compiler, and `state` stays
  required under P8 regardless. Note for whoever picks it up: there is no numbered `RMn` for the 0.3
  orthogonal-axes work — it shipped in 0.3 and is tracked only in COMPILER.md, which is part of why
  this gap sat unattended. Reported as S5 in [CONSUMER_SUGGESTIONS.md](CONSUMER_SUGGESTIONS.md).

- **Rename the compiler's resolution master switch.** `compile_module(resolve_with_ensembl=False)`
  now *warns* when an injected `resolution.csv` is present and being ignored (0.5.2), which closes the
  silent-success half. The name is still wrong — it says Ensembl and means resolution of every kind —
  and a rename is a published-signature change, so `resolve` / `resolution=off|table|cache` is a 1.0
  item rather than a patch.

New ideas enter here as freeform suggestions, then graduate through the design cycle
(feedback → USE_CASES lens → PROPOSAL → shipped or parked as an `RMn` above).


- *Fixed by RM121 (2026-08-20): `stats.genes` now unions the gene column of every family a module
  carries. Kept for the triage record.* **`manifest.stats.genes` was derived from `variants.csv` alone,
  so a table-only module published `gene_count: 0`.** Relayed from just-dna-lite (2026-08-21), originally measured by
  just-module-creator; filed here because neither of us owns `variant_stats` and we could not tell
  whether it had already been reported. `compiler.py` computes
  `genes = sorted({v.gene for v in variants if v.gene})`, so a module whose gene is stated only in a
  PGx or binning table — `pharm_variants`, `haplotypes`, `diplotypes`, `allele_function`,
  `copynumbers`, `repeat_alleles` — publishes `gene_count: 0, genes: []` despite naming its gene on
  every row. The registry indexes `version_genes` straight off that field, so such a module is
  **unfindable by gene** in the catalog. Reported measured on a CYP2D6 `activity_phenotype` module,
  the corpus's own CYP2C19 example, and the shipped HTT manifest.

  Two candidate homes and we have no view on which is right: widen `variant_stats` to union the
  `gene` column of whichever families the module carries, or leave the manifest alone and index the
  PGx tables' `gene` directly registry-side. The first makes `stats.genes` mean "genes this module
  is about" rather than "genes in `variants.csv`", which is a semantic change to a published field
  even though it is additive in type — worth a Principle 3 read before it is treated as a minor.

  Consumer-side context: the symptom surfaces in just-dna-lite's discovery path, but nothing there
  can fix it — we read the field, we do not compute it. Full triage in that repo at
  `docs/reviews/consumer-handoff-triage.md`.

- **An authored `report:` block — let a module say how its rows should be presented.** Proposal from
  just-dna-lite (2026-08-21), from a survey of everything our report decides *for* a module. Full
  write-up with wiring points and the constraint list at
  `/data/sources/just-dna-lite/docs/MODULE_REPORT_CONFIG.md`; this is the format-side half.

  The bulk of what we found needs no format change at all — a module's `Display` block already
  carries `title`/`description`/`report_title`/`icon`/`icon_set`/`color`, and we never read it at
  report time: a locally compiled or registry-installed module gets it copied once into our own
  config at registration, and a module discovered remotely gets nothing at all, even though we fetch
  and validate its whole manifest to decide its kind. That is ours to fix and is planned on our
  side; noted here only because it is the reason the corpus looks like it has no display metadata.
  (One thing worth knowing on your side: `icon_set` is dropped on every path we have, so the
  vocabulary you validate it against has had no consumer here.) What is left over is a small set of
  decisions the *author* is better placed to make than any consumer, and which have nowhere to live:

  - **`categories:`** — key → `{title, description, order}`. Our report carries five hardcoded
    longevity pathway headings with hand-written prose, reachable only through a surviving
    `elif mod_name == "longevitymap"` name gate. The prose is a property of the module. Given a
    place to put it, the special case becomes a data check, and a second module wanting pathway
    sections needs no consumer code.
  - **`sort_by:`** — closed vocabulary over columns that already exist (`weight_abs`,
    `evidence_level`, `effect_size`, `clin_sig`, `priority`, `p_value`, `gene`, `authored`). We
    currently *guess* the ranking axis from the lead table: `abs(weight)` for weights-led,
    ClinPGx evidence rank for `pharm_variants`. That guess is right twice by luck and has no
    answer for the binning families.
  - **`preview_rows:` / a row budget** — how many rows lead before the fold. Ours is one global
    constant applied identically to a 20-row curated module and a 53k-locus ClinVar panel.
  - **`weight_display:` + a declared weight range** — strictly presentational. We are aware this
    borders on `Weighting`, whose docstring explicitly refuses a typed *precedence* field, and we
    are not asking to reopen that: nothing here blends, combines or reinterprets weights. The
    concrete defect is that our colour ramp hardcodes `min(|w|*200, 200)`, an implicit 0–1
    assumption, while RM92 correctly says the scale is free text — so a `log(OR)` module is
    coloured wrong and we cannot tell. A machine-readable range, or simply *do not render a weight
    column*, is the narrow fix.

  Shape we would expect, and which we think keeps it cheap: **advisory, same class as
  `panel`/`authorship`/`license`/`weighting`** — out of `artifact.digest`, out of
  `content_signature`, not reconstructed by `reverse_module`, additive-optional and therefore a
  minor under Principle 3 as amended. Absent is tri-state and must mean *the module has not said*,
  never a default; every module in the corpus predates it, so absent is the normal path for the
  whole 0.x tail.

  One thing we would ask the format to say out loud if this lands, because it is a contract point
  and not a consumer preference: **a `report:` block governs the presentation of the module's own
  content and nothing else.** It must not be able to suppress a consumer's integrity apparatus —
  an inferred/hom-ref-restored badge, a `locus_count > 1` ambiguity caveat, licence attribution,
  module provenance, or the record that a module was skipped. Each of those exists in our report
  because its absence previously read as a positive claim, and a knob that can turn one off is a
  knob that lets a module launder a caveat. Stating the boundary in the field docs is what stops a
  future consumer from implementing it the permissive way.

  No view from us on whether this is one block or several, or whether `categories:` belongs beside
  `module:` rather than inside a `report:` block — the placement is yours.

---

- **An absence that is a decision has no way to say so — `weight`, `weighting:`, `license`,
  `authorship`, and every sparse column.** From just-dna-lite's 2026-08-21 dogfooding pass (D5, D6,
  D12/D26), dispositioned below. One module authors no `weight` on 190 rows and declares no
  `weighting:`; six declare `version: null`, `license: null`, `authorship: []`; `direction`,
  `stat_significance` and `trait_efo_id` are empty across the whole corpus. In every case
  **"deliberately none" and "forgot" are the same bytes** — which is the house tri-state rule aimed at
  *authoring completeness* rather than at data, and the one place we do not apply it.

  Two halves that should not be answered by accident, because one is cheap and one is a schema
  decision. **A per-column fill count in `stats`** is one pass over rows the validator has already
  loaded, turns *what is there to curate* from a question into a table, and commits to nothing. And
  **a way to declare an absence intentional** — which is a new authored surface, full cost under P9,
  and needs a shape before it needs a field: `weighting:` already exists to say a module has no
  weights, so the question may be narrower than it looks (does the *presence* of the block, rather
  than a new field, discharge it?). The compile gate's precedent is that licensing is data rather than
  a flag, and `declared_use`'s is that a third state beats a mode.

- **A resolved ALT set that is a tandem ladder is a row in the wrong family.** From the same pass
  (D13). `superhuman` authors `rs56185968` as one `variants.csv` row with no coordinates and genotype
  `G/G`; resolution expanded it to a **23-allele** ladder (`G`, `GTGTG`, … up to 45 bases), which is
  where 22 of that module's VRS warnings came from. `repeat_alleles.csv` exists for exactly this and
  the authoring skill states the rule, but nothing notices. The signal is already computed, which is
  what makes it attractive.

  What stops it being an item today: *looks like a ladder* is a heuristic, and a false positive tells
  an author to move a row that belongs where it is. Wants a rule sharp enough to be an `info` at worst
  — and note it would have fired on a module whose other 22 warnings were the S67 flood, so the two
  interact.

- **Nothing checks a `conclusion` against the other cells on its own row.** *Numbered as RM279 on
  2026-09-27; the genotype rule shipped as a hint on 2026-09-28, with RM308 and RM309 left.* From the same pass (D14),
  and the reporter measured it before proposing it: **20 hits in 1,418 rows, ≈60% precision by hand
  inspection**, which is why they asked for `warning` rather than `error`. Two of the finds are worth
  quoting because they are exactly what a curation check is for — `coronary` `rs17514846`'s `C/C` and
  `A/A` conclusions are **swapped**, and `rs11591147` is scored `protective +1.2` on `T/T` under text
  saying `GG` is protective. Two candidate rules, neither needing an external source: a conclusion
  naming a genotype **built from alleles at this row's own rsID locus** that is not this row's, and a
  `state` of `risk`/`protective` that the conclusion negates.

  The locus restriction is the idea that makes it tractable — an earlier version of theirs flagged
  *"raised plasma triglyceride (**TG**) levels"*. What has to be designed is the false-positive rate: a
  40% miss on a warning an author reads on every compile is how a channel stops being read, which is
  S68's problem arriving from the other direction.

## Freeform suggestions — the 0.7 idea-book

- **A resolver-ladder rung that consults a configured peer** (S94, just-dna-registry, 2026-09-11 —
  *a suggestion, not a request*, in their words, and filed here rather than as an `RMn` for that
  reason). The ladder every snapshot reads is *explicit argument → `$JUST_DNA_<LANE>_CACHE` → shared
  base → live → `None`*; the idea is a rung between the local snapshot and the live source that asks a
  configured registry, so a thin client with no caches has every enricher command work unchanged
  instead of each consumer coding against an HTTP surface separately — the shape `just-dna-lite`'s
  `Source` discovery already has for modules. The consumer has built the serving half (S91–S93 are
  the field notes from it) and named the asymmetry rather than asking for the client half.

  **The one question worth keeping, and it is the gate, not a detail.** A peer serving *answers*
  drawn from a licence-gated snapshot is a different act from a client downloading that snapshot
  under its own `declared_use`: `check_declared_use` gates a fetch, and a read of an operator-built
  snapshot is not a fetch (`@acquisition-gate-is-not-a-read-gate`) — but a rung that fetches answers
  from somebody else's snapshot is neither of those two, and the licence table has no row shape for
  it. ClinPGx and PharmVar are CC BY-SA + no-sale with a personal key; whether an answer served over
  HTTP is a redistribution is outside what RM27 designed: RM27 shipped redistribution as record-only,
  enforced by the registry at *publish*, and a served answer is neither a publish nor a fetch
  (`@redistribution-ungated`). So the design order is: settle what a served answer is under each
  gated source's terms, *then* the rung. Not before, because a rung that works for Ensembl and ClinVar
  and silently also works for PharmVar is the failure mode.

  Two smaller things a design would have to say: a peer's answer is a fourth provenance beside
  `snapshot` / `ensembl-rest` / `ensembl-live` and has to be labelled as one in `checked` (S93 made
  the labels the payload's contract); and `--offline` has to mean *no peer either*, since the
  operator's word for "reach nothing" cannot quietly exclude the one hop that reaches something.
  Nobody has asked for this; when somebody does, start from the licence question.

- **A declared dependency graph over a module's derived sidecars** (S112, just-module-creator,
  2026-09-24 — *"offered as an observation, not a design"*, and filed here rather than as an `RMn`
  for that reason). `expression_effects.csv` is computed from `resolution.csv`'s coordinates and,
  since RM259, can also be computed from the MANE lane's candidate genes. Nothing records that, so a
  consumer re-deriving one sidecar cannot tell that another one built from it is now stale, and
  orders its passes from knowledge nobody wrote down.

  **The shape exists one layer out.** A cache lane's parents are a field
  (`@a-derived-lane-has-parents-and-an-absent-parent-is-not-an-empty-result`), and a parent that
  moved is reported, never silently rebuilt. Spec-directory sidecars have no such field. Today's
  settled answer for downstream staleness is delete-to-regenerate (`@sidecar-authoritative`), which
  costs nothing since 0.7. So this is not a defect to re-file, and it is not a cascade either.

  **What a design would have to answer first.** What does it mean for `expression_effects.csv` to
  depend on `resolution.csv` when it is keyed on `variant_key`, which is rsID-first and does not move
  when a coordinate does? A row can be stale in its *distance* column while its key is still right.
  So a dependency is on columns, not tables, which is what the reporter wrote. Second, a staleness
  signal needs a baseline, and a merge-not-clobber sidecar's rows were written on different runs. Per
  row, the question is which parent state each row was computed from, and no sidecar records that
  (`@currency-cannot-be-a-column`). Nobody has asked for the cascade itself; the observation is what
  was offered.

- **~~A measure kind for base-modification fractions~~ — promoted 2026-09-30.** The VCF 4.5 audit
  (§ 6) parked it for lack of demand. The maintainer then named demand (PacBio samples arriving), and
  [METHYLATION_PACBIO](probes/METHYLATION_PACBIO.md) measured what PacBio users actually hold. The
  per-base VCF 4.5 `M5mC` shape this bullet described has no PacBio producer. What exists became
  RM317 (TRGT `FORMAT/AM`, FMR1), RM318 (imprinting regions in BED/TSV) and RM319 (TRGT's `MC` count),
  all in [ROADMAP_0_8.md](history/ROADMAP_0_8.md).

## Consumer note (just-dna-lite, 2026-08-21) — a dogfooding pass over ten modules, and the eleven findings that are yours rather than the plugin's

**Nothing here is a request to change an artifact, and none of it is urgent.** We ran a
revision/curation pass over all ten modules in `data/interim/v1_port/` driven entirely through the
installed authoring surface (just-module-creator 0.18.0 against format / compiler / enricher
**0.6.6**), and wrote up 26 findings in
`just-dna-lite/docs/MODULE_DOGFOODING.md`. Seven of
them are the plugin's. The rest are compiler- or enricher-tier and are listed here so the plugin
maintainers do not have to relay them. **All ten modules validate clean with zero errors** — every
item below is about what a green run does and does not tell an author.

The corpus is a fair sample of the awkward cases: six hand-curated Gen-I ports (8–528 variants), three
ClinVar-drafted panels (57k / 70k / 309k variants), and one `pharm_variants`-led PGx module.

### The one we would rank first

**`_verify_vrs_ids` emits one warning per allele, and `_vrs_coverage` aggregates — so the
better-resolved module produces the flood.** (`compiler.py:2648` / `:2680`; § D2.)

| module | resolution rows | with `vrs_id` | indel rows | indel rows **with** `vrs_id` | warnings from `validate_spec` |
|---|---|---|---|---|---|
| `superhuman` | 101 | 101 | 47 | **47** | **85**, of which 80 are one VRS line per allele |
| `cardio` | 57,595 | 30,785 | 26,810 | **0** | **7**, of which 1 is the aggregated coverage line |

An absent id is "nothing to check" and lands in one tidy coverage sentence; an id that is *present and
not offline-justifiable* gets its own warning. Same underlying fact — an indel identity needs the
reference sequence — reported as one line or as eighty depending on whether the enricher happened to
mint something. A 190-row module is the worst case in our corpus, and it is the size a human is most
likely to be working on interactively. `_vrs_coverage`'s grouping already exists one function away.

### Presentation of findings (compiler)

- **§ D3 — `warnings` is `list[str]` with no code, no count and no cap.** On `superhuman` the three
  warnings an author can act on (8 het / 31 hom-alt / 46 ref-hom genotypes with no row) are items 83,
  84 and 85. A `warnings_summary: {code: count}` beside the list would be enough and breaks no caller.
- **§ D4 — nothing marks a warning an author cannot clear.** The VRS ones say it themselves
  (*"minted upstream by the enricher, not recomputable here"*) and sit at the same level as a real
  curation gap. `compiler.py:2634` already reasons about exactly this — *"a finding no authored edit
  could clear is not a `strict` matter"* — and applies it to severity but not to presentation. The
  `blame` discriminator is already computed.

### Messages that mislead

- **§ D19 — the `panel:` deprecation says "nothing else is lost", and for a drafted panel that is
  false.** (`compiler.py:3425`.) `cancer`'s block carries **425 genes**, a `significance` filter and a
  `reference_sha256`; the replacement — the licence row's `dataset` — carries `clinvar_2026-06-27`, a
  release *name*. `validate_spec` reports `gene_count: 298` for that module, so 127 panel genes yielded
  no variant and only the block being deleted distinguishes *not in the panel* from *in the panel,
  nothing found*. Worse, **`cardio`'s `dataset` cell is empty** — it was drafted 2026-08-10, before the
  drafter filled it — so following the instruction deletes its only record of which snapshot it came
  from, and `refresh_sidecar` will not backfill a sidecar that is already present. A conditional
  warning, or carrying `panel` into `manifest.json` the way `weighting` is, would settle it.
  **Update:** S69 shipped the message half (the warning stopped claiming nothing else is lost); the
  home-for-the-three-fields half is [RM265](ROADMAP_HISTORY.md#rm265--the-panel-deprecation-has-no-accepted-signal-on-the-replaced-branch-the-warning-fires-whether-or-not-you-need-the-three-fields-it-tells-you-to-keep-the-block-for)
  (S114), which showed the replaced-branch warning is unclearable for a module that needs them.

### Absences that pass in silence (compiler)

Each would be one extra clause on a warning that already fires, and the closure warning is the model —
it fires correctly on all ten.

- **§ D5 — `superhuman` has 190 rows with `weight` empty on every one and no `weighting:` block.**
  Green strict compile, `weights_rows: 190`, no remark. "Authors none deliberately" and "forgot" are
  the same bytes, and `weighting:` is the field that exists to tell them apart. We sum `weight` per
  module, so it renders 0.0 across the board while showing 190 findings.
- **§ D17 — eight of ten modules carry no `verification.json` at all** and nothing says so, while the
  two that do get a closure warning. *"A check that could not run is not a check that passed"* has no
  counterpart for the check that was never run.
- **§ D12 / D26 — the six curated modules declare `version: null`, `license: null`, `authorship: []`,
  and their `sources.csv` carries only an `ensembl / resolution` row** — nothing at
  `layer: annotation`. All six render *Not stated* for version, digest and terms in our report's
  *Modules in this report* table, which is the table that exists to tie a report to the bytes behind
  it. The licence compile gate is scoped to PGx sources, so originally-curated content gets no signal
  in either direction — no nag, and no way to record *deliberately unlicensed for now*.

### `stats` (compiler)

- **§ D7 — for a `pharm_variants`-led module the scalar counters are `0`, not `null`.** `pharmgkb`
  (1,482 rows) reports `variant_count: 0`, `unique_rsids: 0`, `study_count: 0`, with the real number
  only in `table_rows`. `unique_rsids: 0` is wrong rather than inapplicable — the table is keyed on
  `rsid`. This is the tri-state rule the format enforces everywhere else (*"null never means zero"*),
  inverted in its own output. A family-independent `row_count` would also help.
- **§ D6 — `stats` reports fill for `genes`/`clinvar`/`pathogenic`/`benign` and nothing else.** Five of
  our six curated modules have `category` empty on every row and `categories: []` is reported without
  comment; `direction`, `stat_significance` and `trait_efo_id` are empty corpus-wide. A per-column fill
  count is one pass over rows the validator has already loaded, and it turns *what is there to curate*
  from a question into a table.
- **§ D9 — `IFNL3;IFNL4` counts as a gene.** `pharmgkb` reports `gene_count: 33` including all three of
  `IFNL3`, `IFNL4` and `IFNL3;IFNL4` (33 rows carry the joined cell, straight from the ClinPGx export).
  Nothing flags a delimiter in a single-valued cell.

### `verification.json` (enricher)

- **§ D16 — the record counts findings and does not keep them.** `cancer`:
  `clinical_significance`, 141,616 subjects, **20 findings**, `detail: null`. `pathogenic`: 618,629
  subjects, **32 findings**, `detail: null`. Fifty-two rows in our two largest modules assert a
  `clin_sig` ClinVar disagrees with, and there is no way to learn which — no sidecar, and
  `review_queue` covers overrides rather than check findings. The MCP instruction block is emphatic
  that a mismatch means *check both sides*, and neither side is checkable for a finding you cannot
  name. A `verification_findings.csv` keyed on `variant_key` with both values would close it. Related:
  nothing rolls the count up into `validate_spec`, so a pass driven by the validator never learns the
  record exists.
- **§ D20 — `producer` is top-level over a merged record set.** `check_identifiers` on `cancer`
  correctly **preserved** the 0.6.4-produced `clinical_significance` record and appended three — and
  rewrote `producer` to `just-dna-enricher 0.6.6`, so the file now attributes to 0.6.6 a record it did
  not produce. `checked_at` survives, so it is recoverable. `producer` looks like it belongs beside
  `source`, `release` and `checked_at` on the record.

### Two the linter could take, and one routing question

- **§ D14 — nothing checks `conclusion` against anything, including the other cells on its own row.**
  It is `required`, `redundancy_bearing: null`, and absent from `attestation_bearing` — all correct,
  and none of that implies it cannot be *checked*. `lint_rows` over twelve real `thrombophilia` rows
  returned `errors: 0, warnings: 0` on a set containing `rs1799963 A/A` → *"**GA** carriers have 6.74x
  risk"* (the `A/G` row above it says *"GA carriers have 2.8x"*), `rs2519093 C/T` → *"**TT** genotype is
  associated…"*, and `rs1799889 G/G` with `state: risk` under text reading *"…is not increased"*. Two
  rules, no external source:
  - a conclusion naming a genotype **built from alleles at this rsID's own locus** that is not this
    row's — measured **20 hits in 1,418 rows** across the six curated modules, precision ≈ 60% by hand
    inspection, so `warning` not `error`. (The locus restriction is what makes it usable: an earlier
    version flagged *"raised plasma triglyceride (**TG**) levels"*.) The two worst are `coronary`
    `rs17514846`, whose `C/C` and `A/A` conclusions are **swapped**, and `coronary` `rs11591147`,
    scored `protective +1.2` on `T/T` under text saying `GG` is protective.
  - `state` is `risk`/`protective` and the conclusion negates it.
  - A third shape we are **not** proposing as a rule but would like somewhere to record a decision
    about: 480 `longevitymap` rows share a conclusion across genotypes carrying different weights.
    Plausibly correct for a GWAS port — the association is one statement and only the dose differs —
    but a reader sees identical prose and different numbers, and nothing in the module says whether
    that was intended.
- **§ D13 — nothing notices a row in the wrong family.** `superhuman` authors `rs56185968` as one
  `variants.csv` row with no coordinates and genotype `G/G`; resolution expanded it to a **23-allele
  GT ladder** (`G`, `GTGTG`, … up to 45 bases), which is where 22 of that module's VRS warnings come
  from. `module-tables` states the rule (*a repeat count is a binning table, not a variant row*) and
  `repeat_alleles.csv` exists for it. The signal — a resolved locus whose ALT set is a tandem ladder —
  is already computed.

### Two small ones

- **§ D11 — `just_dna_compiler/__init__.py` exports nothing.** `dir(just_dna_compiler)` is `[]`, so
  `from just_dna_compiler import validate_spec` raises `ImportError`; the working import is
  `just_dna_compiler.compiler`. Our own `CLAUDE.md` documented the top-level form, so the drift was on
  both sides — corrected on ours. Flagging only in case the empty `__init__` is unintended.
- **§ D10 — `logo.png` travels through a compile and is not on the registry's roster.**
  `just_dna_registry.specfiles.RECOGNIZED_SPEC_FILES` has 24 names and no image and no log;
  `compile_module` copies both into the output (verified — a compile of `superhuman` emitted
  `logo.png` and `v1_port.log` beside the five parquets). All ten of our modules ship a `logo.png` and
  we consume it in the module cards and the report. Whichever way it should go, it currently survives a
  compile and would not survive a server-side rebuild. No view from us on which is right — we would
  just like it decided and written down.

**Everything above is a note, not a request, and we are not tracking any of it.** Where an entry is
already covered by an item in `PROPOSAL_0_6_PT2` or the minor-deferral file that we have not read
closely enough,
the existing item wins.

### Disposition of the note above — every finding, 2026-08-24

The note arrived in this file rather than in the inbox, so the triage ledger could not see it: an
inbox the ledger cannot see is a backlog nobody sees, which is the whole reason
[CONSUMER_SUGGESTIONS.md](CONSUMER_SUGGESTIONS.md) is the one door. Their prose is left byte-for-byte
above and this is the answer beside it. **Eight of the sixteen findings arrived a second time as
`Sn` items** from just-module-creator and were answered there; the other eight had no ledger entry of
any kind and are dispositioned here, because the reporter says they are not tracking them and an
undispositioned note is one nobody reads again.

**Answered as `Sn`, in [CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md):** D2 → S67
(shipped, the VRS flood is grouped by reason). D3 + D4 → S68 (filed as RM131; the `blame`
discriminator they name is the item). D19 → S69 (the message half shipped — the warning is per-branch
*and* stopped claiming nothing else is lost; the home-for-the-three-fields half is RM265, from S114). D16 → S70 (shipped: `detail` on the clin-sig record and
a findings warning; the sidecar is RM130). D20 → S71 (shipped, `producer` per record). D7 + D9 → S72
(`row_count` and the delimiter warning shipped; the `0`→`None` retype is queued for 1.0).

**D17 — "eight of ten carry no `verification.json` and nothing says so" — does not reproduce, and this
is the one worth reading.** A module with no attestation at all *does* warn: `_closure_warning` is
keyed on the **outcome**, not on the file, and its docstring says so — one sentence covers all three
ways a compile publishes no closure, because what an author needs to know is the same in each.
Verified by deleting `verification.json` from `apoe_epsilon` and re-validating: the closure warning
fires. What is genuinely absent is a statement that *no checks were run*, which is a different claim
from *authoring was never declared finished* — and it is deliberately not made, because warning about
an unverified module would fire on nearly every module in this repository.

**D11 — `just_dna_compiler/__init__.py` exports nothing — reproduces exactly** (`dir()` is `[]`,
`from just_dna_compiler import validate_spec` raises) **and is intended.** CLAUDE.md's own rule is
*avoid `__all__` / pure re-export `__init__.py`s — they obscure where a symbol lives*, so
`just_dna_compiler.compiler` is the supported import path and the empty `__init__` is the policy
rather than an oversight. The reporter corrected their side already. Related and now fixed: **S74**
shipped `load_spec`, because the symbol they actually could not reach was a private one.

**D5, D6, D12/D26 are one finding seen three ways, and it is the strongest thing in the note.** A
module that authors no `weight` on 190 rows and declares no `weighting:`; a `stats` that reports fill
for four columns and nothing else while `direction`, `stat_significance` and `trait_efo_id` are empty
corpus-wide; six modules declaring `version: null`, `license: null`, `authorship: []`. In each,
**"deliberately none" and "forgot" are the same bytes**, which is the tri-state rule pointed at
authoring completeness rather than at data. Filed below as an idea-book entry rather than an `RMn`
because the shape is undecided — a per-column fill count in `stats` is cheap and mechanical, while
*declaring* that an absence is intentional is a schema question, and the two should not be answered by
accident.

**D13 — a repeat ladder authored as a `variants.csv` row — is real and is the sharpest of the
remainder.** `superhuman`'s `rs56185968` resolved to a 23-allele tandem ladder, which is where 22 of
that module's VRS warnings came from, and `repeat_alleles.csv` exists for exactly that. They are right
that the signal is already computed. Idea-book below; it is a check with a clear input, and what stops
it being an immediate `RMn` is that a resolved ALT set that *looks* like a ladder is a heuristic, and a
false positive tells an author to move a row that belongs where it is.

**D14 — nothing checks `conclusion` against the other cells on its own row — is real, is measured, and
the measurement is why it is not filed as a check yet.** Their own number is **20 hits in 1,418 rows at
≈60% precision**, and they proposed `warning` rather than `error` for that reason. Two of their finds
are serious enough to quote: `coronary` `rs17514846`'s `C/C` and `A/A` conclusions are **swapped**, and
`rs11591147` is scored `protective +1.2` on `T/T` under text saying `GG` is protective. A 40%
false-positive rate on a warning an author must read every compile is the thing to design against, and
their locus-restriction is the idea that makes it tractable. Idea-book below. Their third shape — 480
`longevitymap` rows sharing a conclusion across genotypes with different weights — they explicitly did
not propose as a rule and we are not treating as one; it is the *"nothing says whether that was
intended"* problem again, which is D5's shape.

**D10 — `logo.png` and the log survive a compile and are not on the registry's roster — is a real
cross-repo inconsistency and is not ours to settle alone.** Verified on our side: `compile_module`
copies both into the output deliberately (`logo_file`/`log_files` are parameters, `manifest.logo` and
`manifest.logs[]` are published entries). `RECOGNIZED_SPEC_FILES` is the registry's list. Either the
roster grows or the copy stops, and the reporter is right that the current state means a module
survives a compile and would not survive a server-side rebuild. Raised with the registry rather than
decided here; recorded so it is not lost.
