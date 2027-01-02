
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
- **[ROADMAP_0_17.md](ROADMAP_0_17.md)** — items legal in a minor, each waiting on a design question, a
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

**Status:** **0.15.3 is the latest release**: all three packages at `0.15.3`, published on 2026-12-29. 0.16.0 was cut on
2027-01-01 from the `0.16` branch and waits on its publish (its scope is the closed [ROADMAP_0_16.md](history/ROADMAP_0_16.md); the next minor's is [ROADMAP_0_17.md](ROADMAP_0_17.md)). What a consumer
checks and changes for 0.15 is [INTEGRATION_0_15.md](history/INTEGRATION_0_15.md), and for the 0.16 being cut [INTEGRATION_0_16.md](INTEGRATION_0_16.md); every cut since the ones below has its entry in
[CHANGELOG.md](CHANGELOG.md).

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
[ROADMAP_0_17.md](ROADMAP_0_17.md) / [ROADMAP_1_0.md](ROADMAP_1_0.md) hold the deferred items.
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

## RM311 — a `gene_validity.csv` correction the source has since adopted, or superseded, says nothing

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-12-25: until a module corrects a `gene_validity.csv` row) · **Owner** schema (`gene_validity`, `overrides`) + compiler ·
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

**Decided (the pm, 2026-12-25):** the second arm needs a **new code**, so this is a minor. `gene_validity_superseded`
tells the author nothing is wrong and nothing is theirs to do; a correction aimed at a superseded row asks them to look
again, and a code stands for one remediation. The first arm reuses `overlay_answer_vindicated`, whose remedy is the same:
retire the row.

**Parked, the pm (2026-12-25).** No shipped example overrides `gene_validity.csv`, and the case that filed this was a
refuted premise. **Unparks when** a module carries an `overrides.csv` row for that table.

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
could have, which is a new optional table or spec block; two of its three exits ship nothing at all · **Owner** the pm (assigned 2026-12-30: it is research until its placement is ruled on), then the tier that ruling names · **Pairs with**
[RM28](ROADMAP_HISTORY.md#rm28--meta-conclusions-the-predicate-half),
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

### Why it pairs with [RM28](ROADMAP_HISTORY.md#rm28--meta-conclusions-the-predicate-half)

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
[RM28](ROADMAP_HISTORY.md#rm28--meta-conclusions-the-predicate-half)'s surviving *pairing across subjects* clause, and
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

**And one that is not an axis but a corpus: [RM28](ROADMAP_HISTORY.md#rm28--meta-conclusions-the-predicate-half) has a third entry.** snappy's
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

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** its own gate below is met: the acquisition measurement and the per-transcript decision, when a scope the maintainer highlights touches it, or when the roadmap is empty. **2026-12-31: AlphaMissense is not in 0.16, by default** ([D44](DECISIONS.md)); it is asked again at 0.18's scoping.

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

**Licensing is solved, not blocking — do not re-raise it as the reason.** SpliceAI (Illumina-gated),
dbNSFP, REVEL, CADD and PrimateAI are non-commercial or academic-only, and `licensing.csv` plus the compile
gate already confine that to the modules that use them. Two are not, as this entry said until 2026-12-27
(corrected on the pm's check at source, Zulip 655530461): **AlphaMissense's predictions are CC BY 4.0**
(Zenodo 10813168; the CC BY-NC-SA once recorded here is the superseded 2023 deposit), and **Pangolin's
precomputed hg38 scores are CC BY 4.0** (Zenodo 15649338, 12.1 GiB) with its model under GPL-3.0, so
both keep a module sellable. phyloP/phastCons (UCSC, free, queryable per-range rather than a bulk download)
do too; **UCSC has no GERP track under hg38**, only hg19, so GERP is not reachable there for our build.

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

**This entry and [RM28](ROADMAP_HISTORY.md#rm28--meta-conclusions-the-predicate-half) are one axis at two operators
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

**A consumer who needs the answer, and declines this table (2026-12-14, S199 → [RM555](ROADMAP_HISTORY.md#rm555--no-cache-lane-holds-per-tissue-eqtl-effects-so-a-consumer-cannot-say-which-genes-expression-a-variant-moves)).**
just-dna-lite wants per-tissue eQTL effects read at report time from a lane, with no module table. The need this
entry waits on exists now; the shape it would build does not, so the entry stays parked and RM555 carries the lane.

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

**RM819 is built here:** the pinned DOI-only row also carries the article's title, so the compiler's title comparison reads it.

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

## RM637 — after reverse, a manual coordinate-only placement in `resolution.csv` cannot be told from RM601's copied haplotype ALTs, so the membership union withholds on both

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-12-23) · proposed (RM601's residual, filed by the lead 2026-12-22 at its landing on `0.13`; the pm sizes) · **Owner** compiler · *related* RM601, RM251, `@membership-union`, `@resolution-reversible`

RM601 lets the authored resolution row of a coordinate-only haplotype site take the site's sorted non-reference
alleles, and the membership union withholds on the module's own alleles there, since a row built from the module
cannot witness the module. Reverse keeps those rows in `resolution.csv` alone. A row an author placed by hand at a
coordinate-only site, with no `authority`, reads the same after reverse as one RM601 copied from `haplotypes.csv`, so
the union withholds on it too and the manual evidence is lost to the membership check.

What is open: a way to tell the two apart through reverse (the build named the gap, not the mechanism). Whatever
carries the distinction must survive compile, reverse, compile (P7) and stay out of `content_signature` where it is
provenance rather than a claim. Reproduce first with a module carrying one hand-placed coordinate-only row and one
copied row; if no real module carries the first, say so and park the item on that gate.

**Parked, the pm (2026-12-23).** Of the shipped examples only `cpic_gene_pairs` has coordinate-only haplotype sites (nine), and
its three resolution rows with no `authority` are machine-written, so nothing real loses evidence today. **Unparks when** a
module places such a site by hand.

## RM650 — `content_signature` hashes a gene symbol as spelled, so two modules differing only by a gene's case differ in identity

**Severity** low · **Status** open — **a minor, parked** (RM545's parked residual, filed as its own item at the 0.13.0 cut, 2026-12-23, on the pm's word) · **Owner** format, compiler · *related* RM545, RM543, D5, `@anything-keyed-is-normalized`

**What it is.** RM545 part 1 folds a DOI and an ontology CURIE to their key form inside `content_signature`; the gene
symbol was left out. HGNC symbols are mixed case (`C9orf72`), so no case rule is canonical: upper-casing, as RM543
first did, moved a correctly spelled module's identity and was reverted before the 0.12.0 cut (2842eb91). The
canonical spelling needs an HGNC symbol table, which the format tier does not hold offline.

**Parked until** either holds: an HGNC symbol table is readable without a network in the compile path, or a consumer
reports two modules that differ only by a gene's case. Both can be met before this item ships: the first by a
snapshot lane the compile path may read, the second by any report.

## RM653 — a published classification model cannot state a one-versus-rest fit, the probability below which it makes no call, or its accuracy per class

**Severity** low · **Status** open — **a minor, decided: part 2 in 0.14, part 3 in 0.16; part 1 parked (the pm, 2026-12-29)** until somebody wants to carry a published one-versus-rest model that prints every intercept (sized by the pm 2026-12-23: the call floor is one optional column and rides the `meta.csv` lane; no published model in hand can use the other two) · proposed (a new `link` member, an optional `meta.csv` column, and a per-class reference statistic; a feature, so an even minor; the pm sizes which) (S251, antonkulaga on [dna-seq/just-dna-compiler#55](https://github.com/dna-seq/just-dna-compiler/issues/55), 2026-12-23, for just-dna-curation) · **Owner** format (`scoring`, `MetaRow`), compiler (the model checks and the round trip) · *related* RM542, `@vocabulary-on-field`, `@optional-column-legal`, `@field-description-is-a-claim`

**What 0.13.0 holds, probed 2026-12-23.** `multinomial_logit` is one softmax over equations each fitted against one
reference class: exactly one outcome row has empty `versus` and every other `versus` names it. A set where every
outcome states `versus: rest` is refused ("needs one reference class with empty versus"), and a plain logistic link is
refused by `validate_link` as ambiguous. An equation without its intercept is refused too ("needs exactly one constant
and at least one locus term; found 0 constant and 6 locus term(s)"). So nothing is read wrongly today; three published
model facts have no home.

1. **A one-versus-rest ensemble.** By the reporter's reading of Walsh et al. 2017 (PMID 28500464, Table 2's footnote; not read here), the skin model is five
   binomial fits, each class against the rest, presented together. The same betas read as one softmax give other
   probabilities. Needs its own `link` member (a closed-vocabulary addition, so an old-reader break), with its own
   rules: every class carries an equation and an intercept, no `versus`. How a consumer turns five independent
   probabilities into one call (normalise, or take the largest) is a fact of the published model, so the member's
   definition must state it, or a further column must.
2. **A call floor.** IrisPlex's authors name no outcome below 0.7 (the reporter's citation, not read here). An optional `meta.csv` number in [0, 1]: a consumer
   names no outcome below it; empty means no floor. Optional, so minor-legal.
3. **Accuracy per outcome class** (by the reporter, the skin model's AUC runs 0.72 for pale to 0.97 for dark-black). Widening
   `ScoreReferenceRow.statistic` does not fit on its own: the row has no class column, and `value` is defined "in the
   model's score units", which an AUC is not. Needs a class column in the key and an accuracy member (AUC), or a small
   table of its own; the pm picks.

**Not asked:** finding the skin model's intercepts. Its paper prints none, so the format's refusal stands.

**Decided, the pm (2026-12-23).** Part 2, the call floor, is built with 0.14's `meta.csv` rules: one optional number in
[0, 1] on a scored set that yields class probabilities, refused elsewhere and refused where a set's rows state two
values. The lane reads IrisPlex's 0.7 in the paper before an example states it. Parts 1 and 3 wait for 0.16: the one
one-versus-rest model in hand prints no intercepts, so no module could use the member yet, and accuracy per class is
description, not a term of the computation. Part 3 takes a class column and an accuracy member if the 0.16 interview
finds no reason for a table of its own.

**Built (2026-12-23, on the `0.14` branch).** Part 2 only. A multinomial model can state
a call floor. Both commands check its range and agreement across stated values, and
the ordinary meta parquet carries it through reverse. No existing example gained a
floor. Parts 1 and 3 remain open for 0.16.

**Decided, the pm (2026-12-29), on the lead's question (ROADMAP_0_16.md).** Part 1 is parked: the skin model is not one-versus-rest (its paper, PMID 28500464, says it is
"based on multinomial logistic regression"; only the separate betas of its Table 2 are). Part 3 is built in 0.16 on `score_references.csv`: an optional `phenotype` in the key, and
`statistic` gains `auc`, whose `value` lies in [0, 1] and which has no `level`.

**Built (2026-12-29, on the `0.16` branch).** Part 3 adds `auc` and an optional keyed `phenotype` to
`score_references.csv`. Both commands check each multinomial class against the model's outcomes, including the
reference class. Identity AUCs name no class. Distribution checks skip AUCs. Altered Catalog scores withhold
them and reverse recovers them. Part 1 stays parked and part 2 shipped in 0.14. The test figures are made up.
The `hirisplex` example gains no rows pending published figures for its 2014 refit.

**Residuals** none of part 3: the `rs334_dosage` closure was refreshed after RM732 (`2bbbe0f6`), and the 0.16 integration note names RM771 and RM773. Part 1 stays parked in this entry.

## RM674 — the placement witness judges a multi-ALT mirror locus whole, so a swapped allele both witnesses hold reads `unplaced`

**Severity** low · **Status** open — **a minor, decided: 0.19** (moved out of 0.17 after its sixth pass, the pm, 2027-01-01; taken out of 0.16 after review round 2, the pm, 2026-12-30; design first; its design is [`PROPOSAL_0_17.md`](proposals/PROPOSAL_0_17.md), whose § 4, a verdict per ALT, is parked as RM812; its acceptance test is `enricher/tests/test_mirror_matrix.py`; round 2's Classes 1, 3 and 4 are its evidence) · **Owner** enricher (`placement_witness.compare_placements`, RM449's settle) · *related* RM533, RM536, RM449, `@hosting-tri-state`

**What is wrong.** At rs746071566 ClinVar and ClinVar-GKM both hold `13:48037782 AGGAGTC>A` and `A>AGGAGTC`, so the
witnesses place both events. Ensembl's insertion locus is `A>AGGAGTC,AGGAGTCGGAGTC`, and its second ALT is witnessed
by nothing, so the locus verdict is `unplaced`. RM533's drafter reads the mirror's locus verdict and drafts the site as
if the deletion alone were witnessed; RM449's settle at compile reads locus verdicts too, so both agree and all nine
compiled rows land on the deletion. The rows are placed correctly today, but only because of an unwitnessed second
ALT: the "same_event on both" arm cannot fire when the mirror sits on a multi-ALT locus.

**The repair proposed.** Judge the swapped allele itself, splitting the mirror locus per ALT inside
`compare_placements`, so every reader (the drafter and the settle) gets an allele-level verdict from one rule. RM533
keeps the locus reading and says so (round 4: "the deletion's locus is `same_event` and the insertion's is not").
Measured on the four snapshots RM533 names: the per-ALT reading would refuse rs746071566 and draft 3 of the 13 sites.

**Decided, the pm (2026-12-24): 0.16.** The compiled rows are right today, each placed on the deletion with its `ref`, and
RM673 covers the case where a later witness release leaves them unplaced. The per-ALT split changes a verdict every reader
of `compare_placements` shares, so it gets its own measurement over the whole snapshot, not a late round of 0.14.

**Review round 2 at rs746071566** (`A` is the reference, `M` the shorter insertion and `L` the longer).
**Class 1.** Sibling genotypes could take opposite reference alleles under one key, or enrichment could
write a locus no row filled. Both modes refused all six orders of `A/A, A/L, L/L`, including the two
starting with `A/L` that 0.15.3 accepts.
**Class 3.** The first row alone could decide which ALTs survived for `pharm_variants.csv` and
`haplotypes.csv`. After `A/L`, a drug response for `A/M` or a haplotype carrying `M` could land on
`A>L` without a warning.
**Class 4.** When no deletion survived, the compiler could fill both an insertion group and one
of its own ALTs. In either order, `A/L` and `M/L` produced four weights rows instead of two,
including an `M/L` row on `A>L`.


**A fifth pass, built and not merged (the lead, 2027-01-01).** PROPOSAL_0_17's rule was built on `build/017-mirror`
(`c09c8bb1`, marked not for merge): one direction-selection function asked by both tiers, and the matrix rewritten to
§ 6 item 1's assertions (235 input sets, green; 8 of 9 red on the unchanged source). An adversarial review then broke
it four ways, three of them regressions against 0.15.3: (1) a row stating the rsID and its own coordinate loses its
claim, so modules that compiled are refused, and for `rs,13,P,M,A,A/M` beside `rs,,,,,L/L` keeping the claim is not
enough, since the module then holds two REFs at one site, which the proposal does not decide; (2) a row with a start
and no `ref` is filled on a locus without its allele, no finding, because the excluded direction leaves one candidate
and the hosting test is skipped; (3) excluding a direction switches off the witness inside the chosen one, so extra
rows are filled on loci lacking the allele with `strict` passing (17 of 1,500 generated tables, 9 passing strict);
(4) the enricher still decides by the first row when a coordinate row precedes an rsID-only one (in 0.15.3 too). One
design question beside them: a row with a `ref` and no coordinate loses its position to its sibling's vote. What
held: no generated rsID-only table lost a pass (strict 125 to 143 of 1,500), every round trip, and `--rederive`
equal to a fresh run. The matrix is weaker than it reads: it does not test rule 4, no longer compares findings, and
lacks the rsID-with-coordinate, start-only and two-REFs-with-a-witness shapes. The review, its scripts and outputs:
`data/interim/mirror-review-0.17/REPORT.md` in the lead's clone (git-ignored). **Both decisions are made (the pm,
2027-01-01, PROPOSAL_0_17 § 7):** a row that states a `ref` keeps the event it names and stops the vote when it names the
other one, so 0.15.3's rules decide; a row with a `start` and no `ref` votes. One sixth pass; if its review breaks it, the
piece leaves for 0.19. It does not hold the 0.17 cut.

**The sixth pass stopped at its own gate (the lead, 2027-01-01).** Built from PROPOSAL_0_17 § 7 on `build/017-mirror`
(`4a008052`, not for merge). Every case of the fifth pass's review passes, with a seeded generated run and the
comparison with v0.15.3 in the suite: 200 tests pass and one fails, kept in the suite as found. For `rs746071566`,
`A/A`, with recorded loci `A>AGG` unplaced, `AG>AGG` with no verdict and `AGG>AG` `same_event`, v0.15.3 fills the
deletion; the pass excludes the deletion and fills both insertions, and `AG>AGG` does not carry `A`. § 7's settle
leaves both candidates eligible, so choosing one needs a rule § 7 does not state. By the pm's limit (one sixth
pass) the piece leaves 0.17; the builder's report is `data/interim/mirror-review-0.17/SIXTH_PASS_REPORT.md` in the
lead's clone.

**Moved to 0.19 (the pm, 2027-01-01), by the limit set before the pass.** v0.15.3's fill at that set is wrong as well (the deletion
`AGG>AG` lacks `A` too, the lead), so neither version is right there and no placement of ours is a reference for it. Where 0.19's design
starts: PROPOSAL_0_17 § 2 asks whether a direction spells every allele **under one `ref`**, and then keeps the whole direction. Keeping
only the loci of the `ref` that answered yes would leave `A>AGG` here and drop `AG>AGG`. Not run, and not to be built as a seventh pass in
0.17. Until then the known issue stays in the upgrade notes.

## RM683 — a non-human module's enricher passes have no source: each pass is refused for a non-human species where a per-species source exists

**Severity** low · **Status** open — **a minor, decided: part 1 in 0.14, not holding the cut; part 2 in a later even minor, read again at 0.18's scoping, only by wrapping sources others publish (D38); it left 0.16 on 2026-12-30 by its stated default** (sized by the pm 2026-12-24, the person told and free to change it; S267, just-dna-lite's correspondence for its maintainer, 2026-12-24, on the 0.14 preview) · **Owner** enricher (per-pass source tables, new lanes) · *related* RM652, RM666, RM667, `@licensing-as-data`, `@a-cache-lane-has-three-stages-and-a-list-cannot-say-which-are-missing`

**What happens on 0.14 as built.** RM667's `pass_species` refuses the human-only sources (dbSNP, ClinVar, gnomAD, the
GWAS Catalog, PharmGKB and the rest) for a module stating another species, and only the literature pass runs. That is
right as a guard: a dog is never answered from a human source. The asker's maintainer asks that the refusal be the
fallback, not the end state: each pass should have a source per species where one exists.

**Sources the asker names** (not checked by them or here for licence or coverage): the European Variation Archive (rs
identifiers and allele frequencies for dog, cat, cow, horse and mouse; where non-human dbSNP went), Ensembl Variation and
VEP per species (the same lane shape as the human Ensembl lane), OMIA (variant to trait or disorder, the nearest thing to
ClinVar), MGI for mouse, Animal QTLdb for livestock traits. Today their curators place dog and cat variants by hand and
lift between builds with NCBI chains. They offer to test on their dog module and five public animal VCFs.

**What it needs first** (before any candidate): a probe of each named source's real files and terms (`@probe-the-real-file`,
`@no-named-licence`), and the person's choice of which species and which passes come first.

Candidates:

1. **A per-pass source table keyed by species**, `pass_species` reading it: a pass runs where its table names a source
   for the module's species and is refused, as now, where it names none; each source a cache lane with its licence row.
   The first rows from the probe, the asker's dog first. Cost: a lane per source per species, each with the three stages
   and a licence row; a feature minor of its own.
2. **One source first, no table**: EVA for placement and frequency (the dbSNP pass's non-human half), the rest refused.
   Cost: a second species-aware pass later means the table anyway.

**Measured the same day (S268, the forge's issue #63, the curators, on the merged `0.14` branch; a person's words:
"The enrichment step MUST LOOK IN SPECIES SPECIFIC databases").** Ensembl is species-aware: `info/variation/
canis_lupus_familiaris` lists EVA, dbSNP, Archive dbSNP, DGVa and OMIA. A curated dog row (SLC2A9, CanFam3.1 chr3
69,456,869 G>T, the reference base checked), lifted to ROS_Cfam_1.0 by UCSC's chain to chr3 70,212,531, gets exactly
one record from `overlap/region/canis_lupus_familiaris/...?feature=variation`: rs1152388406, G/T, source EVA,
`missense_variant`. So candidate 1's first row can be **the Ensembl resolution link with the species in its path**,
for every species the 0.14 assembly table names (dog, cat, cattle, horse, mouse are Ensembl species), the refusal kept
for the human-only sources (ClinVar, gnomAD, PGS Catalog, CIViC, IPD-IMGT/HLA, the GRCh38 reference). An old-assembly
position needs lifting first; until a lift exists, the refusal says so (`@published-identity-not-liftover` governs
which lift, if any, is legal). The `fully_resolved: True` beside the refusal is RM684.

**Sized, the pm (2026-12-24), in two parts.** No choice of species is needed for the first: one Ensembl link serves all five.

**Part 1, 0.14: `enrich` places an rsID of a non-human module through Ensembl's own species.** If it is not green when the rest of
0.14 is, it goes whole to 0.16.

- **Measured 2026-12-24** (`info/assembly/<species>`): Ensembl serves exactly the newest build of each species in our table, name
  and accession alike: `ROS_Cfam_1.0`, `F.catus_Fca126_mat1.0`, `ARS-UCD2.0`, `EquCab3.0`, `GRCm39`. Each has EVA release 8.
  `variation/canis_lupus_familiaris/rs851828354` answers `32:4533621 G/T` on `ROS_Cfam_1.0`, the FGF5 variant of the dog example.
- **The guard:** a row is written only when the answer's `assembly_name` equals the module's `genome_build`. An older build
  (`CanFam3.1`) is declined, and the message names the build Ensembl serves. Nothing is lifted.
- The species goes in the path from the module's taxon, so a human endpoint is never asked. The other links stay declined.
- The alleles are read on the forward strand, and the reference base is checked against `sequence/region/<species>`. A
  mismatch writes no row. Unreachable is reported as not asked. The licence row is Ensembl's.
- **Tests:** a recorded answer for each species; the older-build refusal; an answer on another assembly withheld; a
  minus-strand answer; no request to a human path, asserted on the URLs; one live test marked `network`.

**Part 2, 0.16, narrowed by [D38](DECISIONS.md) (the person, 2026-12-24): this repository wraps animal sources, it builds none.** A pass
gains a species when one of these exists, and candidate 1's table of sources by pass and species names it:

- **a database that already answers**, asked live, as part 1 does with Ensembl;
- **a parquet another repository built and published**, read as a cache lane with no builder here. The human Ensembl
  snapshot is the precedent: [prepare-annotations](https://github.com/dna-seq/prepare-annotations) builds it, and the lane states that as its `unbuilt` reason.

So reducing OMIA, EVA's bulk files, MGI or Animal QTLdb to a snapshot is prepare-annotations' work, or the asker's. just-dna-lite's
side says it is building an Ensembl parquet per species. A lane for it opens when a published one can be read, with its layout,
release label and licence stated. The layout to match is the human snapshot's (`just_dna_format.snapshot`).
The person: the API serves until parquets exist for cats and dogs. From then the parquet is asked first for that species, and the
API after it, as for human. The pm's probe of those
sources' raw files is dropped; what is left to check is each published file and its terms.

**The Ensembl parquets exist (the pm, 2026-12-25).** prepare-annotations published five on 2026-12-25, one per species of the
0.14 assembly table: `just-dna-seq/ensembl_variations_split_` + `canis_lupus_familiaris`, `felis_catus`, `bos_taurus`,
`equus_caballus`, `mus_musculus`. Each `release.json` states Ensembl 116, the taxon, the assembly and the licence, and each
assembly is the one our table names. Their README calls the layout a preview that waits for our reader. So this half
waits on nothing outside; it stays 0.16's, and the build reads the files themselves first.

**Built (2026-12-24, on the `0.14` branch).** Part 1. `enrich` places an animal module's rsIDs through
Ensembl's own species. `ensembl_species.ENSEMBL_SPECIES` maps each non-human taxon of the format's
`ASSEMBLIES` to its Ensembl species (dog, cat, cattle, horse, mouse; a test holds the two equal), and
which assembly a species is served on is read in band from `/info/assembly/<species>` on every run that
asks. Probed that day, all five served assemblies are `ASSEMBLIES` keys with the same accession:
ROS_Cfam_1.0, F.catus_Fca126_mat1.0, ARS-UCD2.0, EquCab3.0, GRCm39. A module on the served assembly gets
its rsID-only subjects asked by batch POST, with each omission asked again by GET. A placement is a
`resolution.csv` row with `source=ensembl-rest`, `authority=ensembl`, `genome_build` set to the module's
build and `source_release` set to Ensembl's data release, and the Ensembl licence row lands inside the
table's commit. An answered absence is a `not_found` row. That means only the 400 whose body names the
rsID as not found for the species: a misspelled species is a 400 too, and that one is could-not-ask.
Nothing else writes a row. An unreachable rsID is named on `unreachable_rsids`. A record mapped only on
another assembly or off the table's chromosomes is withheld with its reason. So is an indel whose anchor
base cannot be read; the base read is kept only when the reply's `id` names the module's assembly,
because Ensembl answers a `coord_system_version` it does not serve from the one it does. Loci the
genotype cannot host become an `AlleleMismatch`. A module on an older build (CanFam3.1, ARS-UCD1.2,
GRCm38, …) is declined by name, with both assemblies and accessions, and nothing is lifted. Under
`--offline` the rsIDs are nobody-asked (`unconsulted_rsids`), because the `ensembl` snapshot lane is
human. `EnrichmentResult.species_link` (`SpeciesLink`: species, build, served assembly, outcome
`asked`/`other_build`/`not_asked`/`unreachable`) says which of these happened. Only `asked` writes, and
both CLI commands print the link and stop saying "resolution unchanged" when it did. The client
`EnsemblSpeciesClient` follows the contract (`EnsemblSpeciesError` > `EnsemblSpeciesUnavailable` >
`EnsemblSpeciesRetired`) and joins the rosters. No new `source` member: it is the same service as the
human live link, and the row's `genome_build` names the species.

**Residuals** RM683 (its own parts, no new id). These are RM683's own, with no new id. (1) **A later even minor, after a probe of their files and
terms, EVA asked only for an rsID Ensembl does not list**: OMIA, EVA's files, MGI and Animal QTLdb. (2) The compiler's table fill is GRCh38-bound
(`resolution_skipped_cross_build`), so a compile of an enriched animal module warns and leaves the
placed rsIDs unfilled. The rows are recorded for when the fill reads another build. (3) Pairs (an
authored rsID and coordinate) are not compared with Ensembl's placement, and a coordinate-only row gets
no rsID back-filled; part 1 is rsID → place only. (4) The records say "Short variant data imported from
EVA". The row carries `ENSEMBL_TERMS` (the brief's terms constant), and EVA's own terms are unprobed
(`@a-hosts-terms-are-not-its-contents-terms`). (5) A reverse-strand mapping is withheld rather than
complemented, since the probe saw none.

## RM722 — the FDA's Table of Pharmacogenetic Associations is public domain and independent of ClinPGx, and nothing drafts from it

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-12-25) · **Owner** enricher (source adoption) · **Motivating case** RM282's survey, [PGX_SOURCE_TERMS](probes/PGX_SOURCE_TERMS.md) § 2 · *related* RM282, RM166, `@pgx-research-only`

RM166 closed the direct FDA route partly because the table's page states no terms. The FDA's website policy does: the
site's text is "not copyrighted" and in the public domain unless otherwise noted. The table holds 147 rows (drug, gene,
affected subgroup, description) in three sections by strength of evidence, as HTML with no bulk file, so a lane would read
a page whose layout may change.

**Unparks when** a module author asks for the regulator's own statement as a source, or the maintainer names the zone. The
pm re-reads this at each minor's scoping. Until then CPIC covers the commercial case, and the labels cross-check (RM166)
already reads the FDA's labels through ClinPGx.

## RM751 — `sv_extents.csv` describes `variants.csv` rows only: CYP2D6's `*5` deletion in `haplotypes.csv` and RM65's copy-number rows have no extent

**Severity** low · **Status** open — **a minor, the haplotype half decided: 0.16; the copy-number half parked with RM65** (sized by the pm 2026-12-27) (the lead, 2026-12-27, RM688's residual (1), filed at the 0.15.0 cut) · **Owner** format (`sv_extents`), compiler (`sv_extent_checks`) · *related* RM688, RM65, RM5, `@symbolic-alleles`

**What happens.** RM688 (0.15) lets an author state how exactly a symbolic allele's breakpoints are known, in
`sv_extents.csv`, and `sv_call_verdict` matches a sample's structural call against it. The table describes
`variants.csv` rows only (`sv_extent_checks.described_variants`). A symbolic allele in `haplotypes.csv`, such as
CYP2D6's `*5` whole-gene deletion, and RM65's copy-number rows cannot carry an extent, so a consumer matching a called
deletion against a star allele's definition has no tolerance to read. PROPOSAL_0_14_PT2 § 9 lets them join under the
same key later.

**What a fix would do.** Extend the rows an extent may describe to `haplotypes.csv` (and, if the measurement supports
it, copy-number rows), with the same duplicate-key and start-range checks. An optional reach of an existing table:
minor-legal, for the pm to size.

**Sized (the pm, 2026-12-27).** The item splits on what each half waits for, because only one of them can be built
today. **The `haplotypes.csv` half is 0.16**: `HaplotypeRow` already states a locus, so letting an extent describe one
is a reach of an existing table with no new gate, and CYP2D6's `*5` is the case a consumer matching a called deletion
against a star allele reads today with no tolerance at all. **The copy-number half is parked with RM65**, whose
coordinate half waits on a real repeat-caller or CNV VCF (RM_TOC): until a copy-number row carries coordinates there
is nothing for an extent to describe, so an extent on it could not be checked. Its unparking condition is RM65's own,
and the pm re-checks it at each minor's scoping (the parking-condition gate audit). No ETA is set here: the lead dates
0.16's items when it accepts the minor's scope.

**Built (2026-12-29, on the `0.16` branch).** An extent now describes a defining `haplotypes.csv`
allele under the same checks as a `variants.csv` allele, after both tables have their placements.
One site can appear in both tables and under several haplotype names. Reverse keeps the authored
extent and recompilation derives the key and place again. The call matcher is unchanged.
Copy-number rows remain parked with RM65 until they have coordinates.

The copy-number half stays parked with RM65.

**Residuals** none

## RM766 — a `LICENSE.txt` edited while a snapshot publish runs goes out under a `license_sha256` that no longer matches it

**Severity** low · **Status** open — **a patch, parked** (the pm, 2026-12-29; a residual of RM740, the lead, 2026-12-28) · **Owner** enricher (`upload._run_snapshot_publish`, `upload._snapshot_plan`) · *related* RM740, RM705, RM386, `@a-publish-may-not-orphan-the-bytes-it-stops-describing`

**What happens.** Since RM740 the plan compares `LICENSE.txt` with the pin in `release.json`. `_run_snapshot_publish` then
reads every planned file again to hash and send it, and checks what the hub holds against that second read alone. An edit
between the two reads passes both checks, and the snapshot is published with a licence its own record does not describe.

**Evidence.** RM740's build reproduced it on the test suite's fake hub by changing the file between planning and upload. No
real publish is known to have done it.

**What a fix would do.** Compare the send's own hash of `LICENSE.txt` with the pin before anything is committed, in the read
RM386 already makes, and refuse with `PlanChangedError`. No public surface moves.

**Tests.** On the fake hub, a licence changed after the plan and before the read is refused with nothing committed.

**Unparks when** a real publish goes out with a licence its record does not describe, or `_run_snapshot_publish` is changed for
another reason, and then this rides along. Parked because it needs an edit during one publish, which no real run has made, and the
fix touches a publish path that works. Rejected: the next patch.

**Residuals** none yet.

## RM769 — a module that changes species keeps the human-only checks recorded in `verification.json`, and nothing says so

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-12-29), until a module that states another species carries a verification record made while it read as human (a residual of RM741; no published module is of another species; when it unparks, RM741's warning code is reused if it can name a check) · **Owner** compiler (the species check beside `_check_derived_species`), format (what a check covers) · *related* RM741, RM706, RM667

**What happens.** RM741 warns on derived tables whose source does not cover the module's species. `verification.json` is not a
table: records written by `check-acmg`, `litvar coverage` or `alphagenome check` while the spec still read as human stay after the
author states another species, and the compiled manifest publishes them as checks of this module.

**Evidence.** Named in RM741's entry from 0.15's review (read, not run) and left out of its build. No published module is non-human today.

**What a fix would do.** Record which checks are human-only beside `SOURCE_TAXA`, held equal to what the human-only passes attest,
and warn once naming them. RM741's code may cover it; a second remedy would need a second code.

**Tests.** Each human-only pass's record written under 9606, the species restated, one warning; a check that covers any species stays silent.

**Residuals** none yet.

## RM771 — `condition_facts.csv` cannot hold about a dozen of the curators' published figures: a rate per 1,000 or 10,000, a range with no middle value, a strict limit, the age of the people studied, a ratio between the sexes

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-12-29), until a reader wants to draw one of the figures left or the curators ask; the units and the reported range are built in 0.16 (residuals of RM763) · **Owner** format (`trait_facts.ConditionFactRow`) · *related* RM763, RM648

**What happens.** RM763's build converted the curators' index of 44 conditions (just-dna-curation at 69e3ee21b): 989 rows went in and came back unchanged.
These did not fit, by line of `index/condition_facts.csv`, header counted:

- **Rates per 1,000** (keratoconus 26, otosclerosis twice 28) and **per 10,000** (eosinophilic oesophagitis 31, primary biliary cholangitis 37). `unit` holds the
  source's own scale and nothing is converted, so each needs a member. PROPOSAL_0_16 § 8 foresaw this: "a source that prints a third unit gets a new member".
- **A range with no central figure** (long-lasting back pain 5, melanoma in women 43). `value` is required, and a midpoint would be invented.
- **A strict limit**: "over", not "at least" (diverticular disease 33).
- **Approximate or exclusive ages** (glaucoma 25, Fuchs corneal dystrophy 27, acne 39).
- **The average age of the people who have it** (trigger finger 12), which is neither onset nor first record. Peak ages likewise.
- **A ratio between the sexes** ("1.7 times as common in women", seven conditions), where the source gives no figure for either sex.

**What a fix would do.** The first two decide themselves and are cheap before 0.16 is published: `per_1000` and `per_10000` in `VALID_CONDITION_UNITS`, and `value` optional
beside a stated interval. The others are the pm's to weigh: each is one to seven rows, and a note can carry them meanwhile.

**Tests.** The rows named above, through compile, reverse and recompile.

**Sized (the pm, 2026-12-29; PROPOSAL_0_16 § 8).** In 0.16: the two units, and a new `interval` member, `reported_range`, beside which alone `value` may be empty. Merely
optional, a row's two ends would have to be called a middle half or a confidence interval, and they are neither. Two listed rows already fit: "over 5 in 100"
is `at_least` 5 with the word in `note`, and back pain's "4 to 20 in 100" is two rows with ages in its source (PMID 26487293). The rest is parked.

**Built, the 0.16 part (2026-12-29, on the `0.16` branch).** `per_1000`, `per_10000` and `reported_range`, each unit with its ceiling, tested on the shapes above
through compile, reverse and recompile. **Still parked:** approximate age limits, the average age of the people affected, a peak age, a ratio between the sexes.

**Residuals** none

## RM772 — a non-human insertion or deletion is placed after a check of its anchor base only, so a REF longer than one base is never compared with the assembly

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-12-29; a residual of RM745, filed by the lead 2026-12-29) · **Owner** enricher (`ensembl_species.EnsemblSpeciesClient`) · *related* RM745, RM700, `@ref-mismatch-causes`

**What happens.** Since RM745 a non-human substitution of any length is written only when Ensembl's sequence agrees with its whole REF. An rsID whose ALTs all change the length gets one read, the
anchor base beside the event. The deleted bases of a deletion are taken from Ensembl's `allele_string` and not compared with the assembly.

**Evidence.** RM745's build ran its control: `G/GT` is placed with no further read. No wrong placement of this kind has been seen, and Ensembl's `allele_string` is the reference by construction (RM700's own note).

**What a fix would do.** Read `start..start+len(REF)-1` for a length-changing locus too, through the same cached span reader, and withhold on a disagreement or an unreadable span as a substitution does. One request more per such locus.

**Tests.** A deletion whose REF disagrees past the anchor is withheld and counted; a matching one is placed; an unreadable span withholds.

**Parked (the pm, 2026-12-29)**, until a non-human deletion is found placed with a REF that differs from the assembly past its anchor base, or that
reader is changed for another reason. Measured the same day on Ensembl's own data: 1,467 deletions from 12 regions of mouse, dog, cow, pig, rat and
chicken, each one's reference allele compared with the assembly over its whole length, and none differs. The check would cost one more request per
locus to find what did not occur once.

**Residuals** none yet.

## RM785 — a mirrored multi-ALT locus is split before it is asked whether it hosts the genotype, so an allele the genotype names is dropped with no finding

**Severity** medium · **Status** open — **a minor, decided: 0.19** (moved with RM674, the pm, 2027-01-01; superseded by RM674, the pm, 2026-12-30) · **Owner** enricher (`enrich.orchestration`) + compiler (`resolution._settle_mirrored_spellings`) · *related* RM674, RM270, RM449

**What happens.** Since RM674 `PlacementCheck.pieces` splits a multi-ALT locus, and enrichment then asks each piece alone whether it hosts the genotype. A genotype naming two of the ALTs has no single piece, and the loose indel rule accepts the wrong one. RM270's `_filled_pieces` has the rule for this (the locus is written whole), but now only ever receives a locus that is already split. Run by the reviewer on both versions, with rs746071566 as `AGGAGTC>A` and `A>AGGAGTC,AGGAGTCGGAGTC`, a ClinVar witness holding the first two events, and the genotype `AGGAGTC/AGGAGTCGGAGTC`:

| | `resolution.csv` | `weights.parquet` |
| --- | --- | --- |
| 0.15.3 | `A>AGGAGTC,AGGAGTCGGAGTC` | ref `A`, alts `[AGGAGTC, AGGAGTCGGAGTC]` |
| 0.16 | `A>AGGAGTC`, `same_event` | ref `A`, alts `[AGGAGTC]` |

The second called allele is no longer at the locus. `strict` passes, no finding names the loss, and it round-trips. It reaches rsID-only rows at a mirrored site, on a fresh enrich or `--rederive`, with a witness snapshot loaded.

The homozygous genotype `AGGAGTCGGAGTC/AGGAGTCGGAGTC` was already wrong in 0.15.3, which fills it on the deletion `AGGAGTC>A`; 0.16 fills it on `A>AGGAGTC` and on `AGGAGTC>A`. Neither has the allele, and the exact piece, `A>AGGAGTCGGAGTC`, is dropped as `unplaced`. That case does warn (`rsid_genotype_reads_as_two_events`, `locus_hosting_undecidable`).

**Why it holds the cut.** It is a silent loss 0.16 brings to a module 0.15.3 handles.

**Repair, as placed.** Hosting is asked of the whole locus, then it is split. Called ALTs that fall in two pieces keep the locus whole (RM270's rule), and an exact spelling is preferred to a witnessed sibling, which closes the homozygous case too. The guard: for every genotype over a mirror's alleles, every called allele is the `ref` or an ALT of a written locus. One sentence in INTEGRATION_0_16 for what is not a defect: `A/AGGAGTC` in `variants.csv` filled one row (the deletion) in 0.15.3 and fills two opposite events in 0.16, `strict` passing with a warning.

The four passes of RM785 were reverted in 0.16 after round 2 found refusals of valid 0.15.3 modules,
silent fills on loci missing a called allele and duplicate fills at the same site.

## RM791 — a `period_prevalence` row with no `population` loses its period, and nothing says so

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, traits T3.3; placed by the pm, 2026-12-30: a warning) · **Owner** compiler (`trait_fact_checks`) · *related* RM763, RM773, RM777

**What happens.** SCHEMAS.md says the author of a `period_prevalence` in `condition_facts.csv` names the period in `population`. The row is accepted with `population` empty (run by the reviewer through the row model), so the figure is published as a share of people over a period nobody can read off the row. RM777 holds the two relations of the same class that are refused before the cut.

**Proposed.** A warning, not a refusal, when `kind` is `period_prevalence` and `population` is empty. `population` is free text, so a filled cell cannot prove that a period is stated, and the check says nothing about one.

**Built (2027-01-01, on the `0.17` branch).** The shared preflight counts `period_prevalence` rows with an empty
`population` in one actionable warning, `period_prevalence_missing_population`. Neither mode refuses a row or
interprets a filled cell. The figure and the blank cell survive reverse and recompilation.

**Built (2027-01-02, on the `0.17` branch).** Only a figure with no population draws the warning. A measured zero
and a reported range count. A row with no figure stays silent. No period is inferred.

**Residuals** none.

## RM792 — no test walks the authored float fields for a negative zero, and `weight` in `variants.csv` loses one on the round trip

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, traits T5's other half; placed by the pm, 2026-12-30) · **Owner** format (the authored row models) + a guard test · *related* RM779

**What happens.** A float column without `canonical_double` stores `-0.0` as such, `reverse` writes `0`, and both `artifact.digest` and `content_signature` move on the recompile (Principle 7). RM779 folds the seven columns 0.16 adds. `weight` in `variants.csv` has the same defect since before 0.16, reproduced by the reviewer; other plain float columns are likely and were not walked. Nobody types `-0.0` by hand, though a script that subtracts can write it.

**Proposed.** A walk over the registry of authored models asserting that every authored float field folds `-0.0`, with `weight` and whatever else the walk finds put through `canonical_double`.

**Built (2027-01-01, on the `0.17` branch).** The authored row validators use `canonical_double` for weights, effects,
quality and match floors, ages, bin bounds, modifier copy number and activity. A registry walk checks both signs
of zero, including vector members, without relaxing positive bounds. A real negative-zero weight keeps both
identities through reverse. The reference examples keep both identities under the old and new validators.
Derived sidecars are unchanged.

**Built (2027-01-02, on the `0.17` branch).** The guard now walks authored and derived models. All twenty remaining
derived columns fold signed zero before hashing or writing parquet. A gene metric keeps its signature
and artifact digest through reverse. No field type or bound changed.

**Residuals** none.

## RM793 — an unreadable readme passes `validate` and stops the compile with a bare `PermissionError` after parquets are written

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, traits T6; placed by the pm, 2026-12-30) · **Owner** compiler (`manifest.ancillary_errors`) · *related* RM768

**What happens.** This is the defect RM768 fixed for the logo, on the next file along. `ancillary_errors` checks only the readme's extension. Run by the reviewer with README.md at mode 0: `validate` answers valid, then `compile` raises `PermissionError` and leaves the output directory holding `meta.parquet`, `model_terms.parquet` and others. It is already in 0.15.3, and rare.

**Proposed.** One readable-file check for every ancillary file, run before the output directory is made, rather than one check per file as each is found. It needs a new error code; the reviewer notes that `VALID_ERROR_CODES` is bound to no published field, so that is not an old-reader break.

**Built (2027-01-01, on the `0.17` branch).** One pass over the selected provenance document, logo and readme
checks readability before output. The parser and logo check supply their own reads. A readme that cannot be
read gives `file_unreadable` in validation and compilation. No encoding requirement was added.

**Built (2027-01-02, on the `0.17` branch).** Both preflights check the verification file and explicit logs before
output. `validate_spec` accepts the same `log_files` override as `compile_module`. Discovery keeps its
warning policy. Input file errors remain with RM823.

**Built (2027-01-02, on the `0.17` branch).** The readme, verification file and named log share
`file_unreadable`. The published logo and provenance codes are unchanged. Input files
remain with RM823.

**Residuals** none.

## RM794 — one age given with two intervals is refused as a duplicate, and the message speaks of units, which is not the cause

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, traits T7.2; placed by the pm, 2026-12-30: the message only) · **Owner** compiler (the duplicate-key message for `condition_facts.csv`) · *related* RM763, RM771

**What happens.** A median age given once with its middle half and once with its 95 % interval makes two rows of `condition_facts.csv` with one key, because `interval` is not in the key. The second is refused, and the message talks about units, so the author looks for a fault that is not there. Reported by the reviewer.

**Proposed.** The refusal stays: one age has one row. The message names the interval when two intervals are what differs, and says that one of them has to be chosen.

**Built (2027-01-01, on the `0.17` branch).** For two rows with the same condition key and different stated intervals,
the refusal names both and asks for one. A change of unit alone still gets the scale advice. Neither the
key nor the refusal code changed.

**Built (2027-01-02, on the `0.17` branch).** Every duplicate refusal uses the stated intervals of the whole group,
even if the first row gives none. The key and the unit-only advice stay the same.

**Residuals** none.

## RM795 — `scaffold` plans a companion table alone and does not say that it cannot form a module

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, traits T7.3; placed by the pm, 2026-12-30) · **Owner** compiler (`scaffold.companions_for`) · *related* RM648, RM763

**What happens.** `scaffold_module(kinds=["heritability.csv"])`, or the same with `condition_facts.csv`, plans no annotation table and gives no warning, though neither table can form a module alone. `studies.csv` does pull one in. `sv_extents.csv` already behaves the same way before 0.16. Reported by the reviewer.

**Proposed.** `scaffold` offers the companion for `heritability.csv`, `condition_facts.csv` and `sv_extents.csv`, as it does for `studies.csv`.

**Built (2027-01-01, on the `0.17` branch).** With no lead table planned, `companions_for` offers the variants and
studies pair for either section fact table or `sv_extents.csv`. The scaffold explains each addition. A requested
lead or one supplied by the panel rules prevents an unnecessary pair. No composition rule changed.

**Built (2027-01-02, on the `0.17` branch).** A lead on disk or supplied by any companion counts. Plans left
without a lead warn, and only created files are called added. The compiler's composition rule stands.

**Residuals** none.

## RM796 — the manifest's `Stats` reads each key with a default, so a statistic nobody computed is published as an empty or zero one

**Severity** low · **Status** open — **a minor, decided: 0.17** (found by RM761's reference example, 2026-12-30; placed by the pm with the traits report, as a guard) · **Owner** compiler (`compiler.manifest`) · *related* RM761

**What happens.** `Stats(...)` in `compiler/manifest.py` reads its keys through `vstats.get(key, default)`. When the pre-flight skipped the stats update for a module with neither a variant row nor a gene-bearing table, the two tier maps fell to `{}`, although every ClinVar tier is promised as a key, and a panel-only module published `clin_sig_counts` empty. The first module of that shape, RM761's ancestry example, showed it. Commit 89b727aa made the update unconditional; the defaulting lookups were not changed, so the next skipped key would be published the same way. Two reviewers of round 1 looked for a second key a real module publishes wrongly and found none, so this is a guard and not a live defect.

**Proposed.** The lookups take no default, so a key `module_stats` did not give stops the compile instead of reaching the manifest as a zero.

**Built (2027-01-01, on the `0.17` branch).** Manifest assembly indexes the preflight statistics directly. A test
compares the keys read with the fields of `Stats` apart from the materialized `weights_rows`. A skipped update
on the ancestry panel stops publication. No calculation or field changed.

**Residuals** none.

## RM797 — the duplicate-key message of an ancestry panel's companion tables quotes whole messages as its examples

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, ancestry, reported as not blocking; placed by the pm, 2026-12-30) · **Owner** compiler (`load.load_authored_table`) · *related* RM761, RM762

**What happens.** When a panel's companion table repeats keys, the findings are gathered into one, and the branch passes the error strings to `_examples` where the repeated keys belong. The file's name then appears four times in one sentence. Run by the reviewer: `ancestry_people.csv: 29 repeated keys (e.g. ancestry_people.csv: duplicate row for key ('same',); ancestry_people.csv: duplicate row for key ('same',); … (+26 more))`. The message is bounded, 217 characters there, so the fault is cosmetic. It is new in 0.16 and reachable only on the new tables.

**Proposed.** The examples are the repeated keys.

**Built (2027-01-01, on the `0.17` branch).** The loader reads the repeated rows' canonical keys from the duplicate
registry using the checker's indices. It shows bounded examples in input order without embedding refusal
sentences. The total and the single `duplicate_row_key` code are unchanged.

**Residuals** none.

## RM798 — `SOURCE_TAXA` has no `dbsnp`, so a human dbSNP placement on an animal module is not named

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, species S4; placed by the pm, 2026-12-30) · **Owner** format + enricher (`spelling.SOURCE_TAXA`, `producers`) · *related* RM741

**What happens.** RM741 warns when a derived table's source belongs to another taxon than the module's. The enricher writes `authority="dbsnp"` on a resolution row, but `SOURCE_TAXA` is held equal to the sources declared in `producers.py`, whose resolution entry lists only Ensembl, ClinVar and gnomAD. Run by the reviewer on the dog example with one GRCh38 row added: `ensembl`, `clinvar` and `gnomad` warn, `dbsnp` does not. A row with an empty `authority` does not warn either. The check withholds rather than misstates, and adding a key later is additive.

**Proposed.** Declare dbSNP on that producer, so `SOURCE_TAXA` carries it. The reviewer's alternative was to flag any resolution row whose own `genome_build` is another taxon's assembly.

**Built (2027-01-01, on the `0.17` branch).** The resolution producer declares dbSNP and `SOURCE_TAXA` records human
coverage. Validation and compilation name the GRCh38 dbSNP placement on the dog example. They still withhold
for a cache row with no authority. No assembly-only check or new licence obligation was added.

**Residuals** none.

## RM799 — `override_rows` says a row has no `authored_ident` when a reader hands it over as an array

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, species S6; placed by the pm, 2026-12-30) · **Owner** format (`catalog_scores.override_rows`) · *related* RM746

**What happens.** `override_rows` accepts `authored_ident` only as a `Sequence`. A pandas-style reader supplies an array, which would raise "has no authored_ident, so its authored alleles are unknown". The failure is loud and its reason is wrong: the cell is there, in a type the function does not take. Found by the reviewer by reading the code, not by a run (no numpy in the environment). Polars works, run on `metaprs_cad_override`.

**Proposed.** An `authored_ident` given as an array is read as the list it holds, since the value is there and valid (the pm, 2026-12-30).

**Built (2027-01-01, on the `0.17` branch).** `override_rows` reads an iterable or the result of `tolist()` once and
keeps the list on the term. Strings, bytes and missing identifiers take the existing refusal. No array library
is required.

**Built (2027-01-02, on the `0.17` branch).** Every identifier must name an identity field. Nested lists, binary
buffers and invalid members get the missing-identifier refusal. Empty lists remain valid.

**Residuals** none.

## RM800 — the workbook and PDF readers leave out comments, drawings, images and attached files without naming them as unread

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, literature L2.2 to L2.4; placed by the pm, 2026-12-30: a known issue of 0.16) · **Owner** enricher (`literature._supplement_text`, `literature._pdf_text`) · *related* RM767, RM770, RM789 (whose build named this as its residual)

**What happens.** A reader that takes only part of a file should name the rest as a gap, or a search that missed a quote counts as complete. `_docx_text` does. The workbook reader says nothing about cell comments, or about text boxes and images (`xl/drawings/`, `xl/media/`), and the PDF reader says nothing about files attached to the PDF. Run by the reviewer with the quote in the part named: a workbook with a cell comment, one with a text box and an image, and a PDF with an attached file each end as `quote_source=supplement`, found 0 of 1, checked 1, nothing unread. It is already in 0.15.3.

It is rare. The pm counted 132 workbooks and 87 PDFs, up to 6 MB each, among the files of 50 of the 51 cited articles RM767 was measured on: one workbook holds an image and one a chart, none has comments or text in a drawing, and no PDF has an attached file.

**Proposed.** Name as a gap `xl/comments*`, `xl/threadedComments/`, `xl/drawings/` parts holding text, `xl/media/`, `xl/charts/`, `xl/embeddings/`, and a PDF's attachments. One parametrized test over `_READABLE_FILES`, each type with a part its reader does not read. INTEGRATION_0_16 § 3 carries it as a known issue until then.

**Not a gap, by the pm's ruling.** A PDF page with both text and an image: 52 of the 87 PDFs have one in their first 60 pages, so most searches would stay open over logos and figures. That a table printed as an image is not read is a documented limit.

**Built (2027-01-01, on the `0.17` branch).** Coverage names workbook comments (including
threaded comments), drawings with text, media, charts, embedded files and PDF attachments
as unread. Hits still count and misses stay unchecked. The reader does not extract those
parts or flag images on PDF pages that also have text.

**Built (2027-01-02, on the `0.17` branch).** The reader now names unread workbook parts by default,
including SmartArt, pivot caches and populated sheet headers and footers. It also names
PDF FreeText annotations, notes and filled fields. It does not extract that content or
treat a PDF link alone as a gap.

**Residuals** none

## RM801 — reading an article's supplements has no time budget outside packed PDFs, and each file from PMC's store has its own download clock

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, literature L4 without its wide sheet; placed by the pm, 2026-12-30) · **Owner** enricher (`literature`) · *related* RM767, RM670, RM789 (whose build named this as its residual)

**What happens.** Only packed PDFs have a reading limit per article, so a large file is slow and never wrong. Measured by the reviewer at nice 18 on a busy host: a workbook of 250,000 rows by 10 columns (6.3 MB, 88 MB unpacked, inside the default allowance) took 241 s, and a Word file of 15 million empty paragraphs (131 kB, 90 MB unpacked) took 171 s. Each object in PMC's store has its own `supplement_seconds`, with no cap on the number of objects and no stop after the first timeout: with a 0.3 s limit and six slow files the article took 2.9 s, and at the default each hung file costs 300 s. 0.15.3 made one archive request per article. A loose PDF from the store also gets its own 60 s of startup and 60 s of reading. Workbook parsing without a limit is already in 0.15.3; the Word reader and the per-object clock are new in 0.16.

**Proposed.** One reading budget and one download deadline an article, on every route, with every parser run through `_bounded` as PDFs are. The sheet with a wide `<dimension>`, the same class's other case, is removed in 0.16 by `reset_dimensions()`.

**Built (2027-01-01, on the `0.17` branch).** Loose supplements and archive members share
120 seconds of parsing per article in a killable child. The client, pass and CLI accept
a reading budget. The listing, objects and fallback or preprint files share the existing
300-second download deadline. Coverage names unread files and keeps earlier hits.
The defaults follow RM815. Its measurement did not time Europe PMC's archive route.

**Built (2027-01-02, on the `0.17` branch).** The client and pass reject supplement limits above
86,400 seconds before work starts. The same ceiling applies to regex matches. If a
reader dies, its file is named and the next file gets a new child. Neither article
clock restarts. This review did not measure the archive route (RM822).

**Residuals** to file: Measure Europe PMC's archive route against the per-article download deadline.

## RM802 — the supplement allowance counts unpacked bytes, not the memory used to read them

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, literature L5; placed by the pm, 2026-12-30) · **Owner** enricher (`literature._safe_xml`, `literature._checked_workbook`, `literature._member`) · *related* RM770, RM670, RM767

**What happens.** Two mechanisms, and no run crashed. (1) `_safe_xml` builds a full element tree to refuse a document type declaration, and `_checked_workbook` discards it. Measured by the reviewer: a 6.3 MB workbook peaked at 1,739 MB, against 488 MB with that check stubbed out; an 83 kB workbook with one 80 MB part peaked at 2,044 MB, and a 131 kB Word file at 1,722 MB. This one is new in 0.16. (2) On some supported Python patch releases `zipfile` unpacks a bzip2 block with no output bound, whatever size the entry declares. A 414-byte ZIP declaring 100 bytes, under a 1,000,000-byte allowance, took the reader from 126 to 882 MB on 3.14.4 and spent 514 bytes of the allowance. 3.13.5 does the same in a standard-library probe; 3.13.16 and 3.14.8 do not. It is already in 0.15.3 for Europe PMC's ZIP and `.xlsx`, and now reaches publisher ZIPs and `.docx`.

**Proposed.** A document type check that builds no tree, and one helper that opens an archive's member, used by `_member`, `_docx_text` and `_checked_workbook`. The reviewer proposes that the helper refuse any method but stored and deflate.

**Built (2027-01-01, on the `0.17` branch).** The Office XML check and Word extraction
stream without an element tree. One opener admits only stored and deflated members in
delivery and publisher ZIPs and both Office readers. The allowance still measures file
bytes and imposes no process-wide memory limit.

**Residuals** none

## RM803 — falling back to Europe PMC searches and charges the files already read from PMC's store a second time

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, literature L7; placed by the pm, 2026-12-30) · **Owner** enricher (`literature`) · *related* RM767

**What happens.** If one name the JATS gives is missing from PMC's store, or one object fails, the whole ZIP from Europe PMC is read, including the files already searched, and they are charged to the allowance and to the 200-file cap again. Run by the reviewer: `a.txt` (0.6 MB) is in both routes under a 1 MB allowance, and the one file the fallback was for ends as `'size cap': ['lost.txt']`. The answer is withheld, not wrong. It is new in 0.16.

**Proposed.** After a finished listing, read from the ZIP only the names still missing or failed.

**Built (2027-01-01, on the `0.17` branch).** After a finished store listing with supplements,
the fallback leaves out the files the store already gave, before counting or opening ZIP
entries, and reads the rest: the names still missing, the failed downloads, and any member the
store never listed (the lead, at the read of the build: skipping an unlisted member settled a
quote present only there as absent). The full archive remains eligible after an interrupted or empty listing.
A replacement hit does not erase a gap for an unread version. Download limits are unchanged.

**Built (2027-01-02, on the `0.17` branch).** The fallback skips a member only when its basename
occurs once in the archive and the store delivered that name and size. Duplicate names
and other sizes are read or named. The reader does not infer identity from a listing alone.

**Residuals** none

## RM804 — an archive member's name is printed whole in the coverage sentence, whatever its length

**Severity** low · **Status** open — **a minor, decided: 0.17** (review round 1, literature L8; placed by the pm, 2026-12-30) · **Owner** enricher (`literature._display_name`) · *related* RM767, RM774

**What happens.** Run by the reviewer: a 5,023-byte `.tgz` holding one file with a 5 MB name gave a coverage sentence of 5,000,348 characters, which the pass logs. It is new in 0.16.

**Proposed.** `_display_name` shortens a long name.

**Built (2027-01-01, on the `0.17` branch).** The reader caps an escaped label at 160
characters including a final ellipsis when shortened. It keeps the whole name for
matching, type detection and reading. The cap applies per name, not to the whole report.

**Built (2027-01-02, on the `0.17` branch).** Every unread filename now passes through the same
escaping and shortening step, including JATS links on failed requests and invalid
archives. The reader still uses the full name for lookup.

**Residuals** none

## RM805 — `heritability.csv` cannot say whether its range is a confidence interval or a spread across studies

**Severity** low · **Status** open — **a minor, decided: 0.18** (review round 1, traits T7.1; placed by the pm, 2026-12-30: a feature, legal later) · **Owner** format (`trait_facts.HeritabilityRow`) · *related* RM648, RM763

**What happens.** `low` and `high` may be a confidence interval or a spread across studies, and nothing on the row says which. A point estimate published with its interval has to drop one of them. `condition_facts.csv` has `interval` for this reason. Reported by the reviewer, who notes that rows written before the column exists will stay ambiguous.

**Proposed.** An optional column saying what the range is. A new optional column is minor-legal, so 0.16 does not need it.

## RM806 — two authored coordinates under one key get one verdict, the first agreeing anchor's

**Severity** low · **Status** open — **a minor, parked** (a residual of RM783; the pm, 2026-12-30: its own item, unparks when a real module has such a pair) · **Owner** enricher (`enrich/orchestration`) + compiler (`resolution.recorded_verdicts`) · *related* RM783, RM747, RM375

**What happens.** `judged_coordinate` is one cell per `resolution.csv` row, shared by every authored row under the key. Since RM783 the enricher judges every distinct authored ALT list under the key and binds the alleles that agree, and it never pools alleles across different anchors: when two authored rows of one rsID state two different coordinates, the cell records the first agreeing anchor, and a row at the other coordinate reads as never judged and keeps its contradiction, even where its own spelling would have been judged the same event. 0.15.3 also gave one verdict per key for two `variants.csv` rows at different coordinates, but it compiled a scoring term beside a respelled variant row, the regression covered by RM808.

**Parked, and its gate.** No module in hand authors one rsID at two coordinates that both spell the source's event. It unparks when a real module does; the gate can be met without this item shipping, since such a module shows itself by an `rsid_coordinate_disagrees` that `enrich --rederive` does not clear.

**Proposed.** The cell holds one verdict per distinct authored coordinate, or the record gains a second row per anchor; which is settled when the item is built, since both move what a published cell holds.

## RM807 — an ordinary one-to-many rsID is enriched for its first row's genotype only

**Severity** low · **Status** open — **a minor, parked** (a residual of RM785; the pm, 2026-12-30: its own item, unparks when a real module is refused by it) · **Owner** enricher (`enrich/orchestration`, the hosting filter) + compiler (`resolution._resolve_from_table`) · *related* RM785, RM674, RM806

**What happens.** When an rsID resolves to several loci at different positions, enrichment writes the loci the first authored row's genotype fits, because the first row supplies the hosting constraint. A second row whose genotype fits another locus then finds no locus that hosts it, and `strict` refuses it: "allele(s) G are not among the resolved alleles at this locus (A/T)". Measured by the lead on v0.15.3 and on 0.16 at 89b727aa, with an rsID placed at `A>T` and, 5,000 bases on, at `C>G`, and rows `T/T` and `G/G`, in both row orders: one locus written, the other row refused, the same in both versions. So it has been so since at least 0.15.3, and `strict` says it loudly. RM785 fixed the same shape at a mirrored site, where the loci share a position.

**It has two halves, and neither works alone.** Enrichment writes every locus some row of the key fits; and the compiler gives rows filled at different positions their own keys, since one `variant_key` cannot name two places. RM785's third pass tried the second half, by the convention a row expanding to several loci already uses (`_expansion_key`), and the pm had it removed before landing: a new way to mint `variant_key`, the day before a cut and for a table nothing here writes, was not worth it.

**Parked, and its gate.** No module in hand has such a pair. It unparks when a real module is refused by it; that can happen without this item shipping, since the refusal names the rsID and the genotype.

## RM809 — a quote replaced by another keeps the old one's verdict, so a passage that is not in the paper is reported as found

**Severity** medium · **Status** open — **a minor, decided: 0.17, candidate 1, with RM810; one sentence of the warning in the next patch** (found answering S291, 2026-12-30; sized by the pm the same day) · **Owner** enricher (`literature`, `_tally_quotes`) + format (`LiteratureRow`) · *related* RM277, RM119, `@sidecar-authoritative`, `@quote-attestation`

**What happens.** The literature pass refetches a pinned citation only when the number of its quotes changed (RM277). Reproduced on `main` (0.15.3)
and on `0.16` (ceb058ec), online, on the suite's recorded payloads: one row quotes the title and is found, 1 of 1. The quote is replaced by *"words
that are nowhere in this article"* and the pass is run again. `literature.csv` still says 1 of 1 in the full text, and the run reports "checked 1 of 1".

**Who meets it.** Whoever follows our own advice: the title warning ends "Replace it with the passage the claim rests on", which changes the
quote and keeps the count. The warning goes away and the unread passage inherits the title's hit.

**Why the known limit is not enough.** `_tally_quotes` says an edited quote at the same count inherits the old verdict, and that the attestation's
binding catches it, since it perishes when `studies.csv` changes. It does perish, and the re-run then writes a new one over the new bytes with the
old verdict in it.

**Candidates.**

1. **(recommended) Record which quotes the verdict is about:** an optional digest column in `literature.csv` over the citation's sorted, distinct locators, each
   labelled quote or regex. A row whose digest differs from `studies.csv` is refetched as a changed count is today, and offline its verdicts go to
   *unexamined*. A row without a digest is one written before the column: asked once online, then pinned. The compiler can say
   the same offline, as `quote_counter_stale` does for a count.
2. **Refetch every quoted citation on each online run.** No column, but it gives up the pin and costs a full-text request per citation per run.
3. **Say it in the docs only.** The false "found" stays.

**Until then:** delete the citation's row from `literature.csv` after editing a quote, and run the pass again.

**Sized by the pm, 2026-12-30: 0.17, candidate 1, built in one round with RM810.** It corrects a check that ships, so it belongs in the
fix minor; it needs a column, so it is no patch; and 0.16 is past its review.

- **The column follows `doi_checked`**, which already records which DOI a stored verdict is about, for this same reason. It is provenance of the
  verdict, so it stays outside `literature_signature`.
- **What is digested** is each locator normalised as the search normalises it, so a respaced quote asks nothing again. The set is distinct and sorted, so
  row order asks nothing again either.
- **A row without a digest** is asked once online. RM810's title is filled in that same visit, never in a second one.
- **Offline, or when the article cannot be reached,** the old verdict is *unexamined*, never found and never missing.
- **Acceptance:** the reproduction above ends at 0 of 1; a quote changed at the same count is refetched; two rows swapped are not; a second run over a filled
  table asks nothing.

**The patch half, in the next patch after 0.15.3:** the title warning tells the author to replace the quote, and that edit is what sets this off. It gains one
sentence: delete the article's row from `literature.csv` before the next run. The sentence goes when the digest ships.
**Built on `main` 2026-12-30, uncut**, with a test that runs the remedy with and without the deletion.

**Built (2027-01-01, on the `0.17` branch).** The pass records `quote_digest` over sorted distinct
locators and refreshes changed and older pins online with full text enabled. Offline, with
`--no-fulltext` or after a failed refresh, the pass preserves the pin, withholds stale verdicts
and writes no new digest for unexamined quotes. The compiler extends `quote_counter_stale`.
No manual deletion or new authored field is needed.

**Built (2027-01-02, on the `0.17` branch).** A completed search records the count and digest even when
no verdict is possible. Unanswered downloads retry. Definite absences and local limits can lower
a count, reported by PMID with the remedy. Replacement verdicts use the pass's source.
`--no-fulltext` fills titles and clears removed quotes without searching for passages.

**Built (2027-01-02, on the `0.17` branch).** A fresh search binds its counts even on an outage.
The next run retries an unreachable body with an open quote. Supplement outages survive
archive fallback and the report gives `--rederive` as the remedy. A stale verdict waits
unless all quotes were found. A current one survives an unanswered repeat search. The
abstract lookup is optional for a retry. The pass preserves identifier sources and limits
drop reports to comparable counts. Compile clears unbound verdict digests before reverse.
No column or status was added.

**Residuals** none.
RM817 (repeat counts and row pairings) and RM818 (current manifest coverage),
both filed and built here on 2027-01-01. RM810's DOI-only residual is RM819, parked with RM358.

## RM810 — a title quoted as evidence is reported only when every quote of the paper is one, and nothing in the module records it

**Severity** low · **Status** open — **a minor, decided: 0.17, candidate 1, with RM809** (S291, just-dna-curation's lead, forge #67, 2026-12-30; sized by the pm the same day) · **Owner** enricher (`literature`) + format (`LiteratureRow`) + compiler (`_cross_check_literature`) · *related* RM118, RM119, RM358, RM809, `@quote-attestation`

**What happens.** `_quote_is_the_title` answers for a citation, not a row, and answers only when every quote is the whole title. Reproduced on
`main` (0.15.3) and on `0.16` (ceb058ec), on the recorded PubMed and full-text payloads the suite uses:

| Quotes of one paper | `titles_as_quotes` | title rows, counted per row | `quotes_found` |
|---|---|---|---|
| two titles | the PMID | 2 | 2 of 2 |
| a title and a passage | empty | 1 | 2 of 2 |
| a title, and a row with a regex only | empty | 1 | 2 of 2 |
| the first 30 characters of the title | empty | 1 | 1 of 1 |

So the title row counts as a located quote and nobody is told. `compile` says nothing in any of the four: the title is not in the module,
so no offline tool can compare.

**What this reopens.** RM118 chose *every, not any* on purpose: a mixed citation "has an author doing the work", and a test pins it. The
argument is about the author. The finding is about a row, and that row's `quotes_found` proves nothing whoever wrote the row beside it.

**Candidates.**

1. **(recommended) Store the article's title in `literature.csv`, and compare per row in both tiers.** One optional column, `title`, filled from the
   summary the pass already fetches. The compiler then compares each quote with it offline, from the quotes as they are now, so an edit clears the
   warning at the next compile. One warning per module, a new code, naming how many rows of how many and the PMIDs. An empty `title` means
   unknown and is said as such, never read as clean. The comparison moves to a function both tiers call.
2. **The reporter's: store a count, `quotes_that_are_titles`.** Cheaper to read, but it goes stale unseen. A pinned row is refetched only when the
   *number* of quotes changes, so an author who replaces 40 titles by 40 passages keeps a count of 40. RM809 is that defect in `quotes_found`.
3. **The enricher's half alone:** count per row and print it. No offline reader learns of it.

**Settled by earlier decisions, unless the pm reopens them.**

- A warning, never a refusal, `--strict` included: whether a title is an acceptable locator is the author's call (RM118).
- `titles_as_quotes` keeps its meaning. The registry publishes it on `/check` and just-module-creator on its report, both as "the quote is the
  title". The per-row count is a new field beside it.

**To decide while building.**

- **A piece of the title.** The reporter counts a quote contained in the title. The logic holds, since such words are found wherever the title is. But the
  message must then say "the title or words from it": "variant interpretations", the genuine passage in our own test of the mixed case,
  is itself a piece of that paper's title. The match should be on whole words; the proposed one also takes a fragment of a word.
- **A regex-only row** is unjudged and is left out of the count, without silencing the rows beside it.
- **A citation by DOI alone** is never compared, although `DoiCitation.title` is in hand. The enricher's half can cover it here; the
  stored half waits for RM358.

**Low since 2026-12-31**, by the reporter's own later note on forge #67: no current module is affected. It keeps its place in 0.17 because RM809 opens the same
table and the same pass; alone it would not be worth a round, and it is the first to leave if that round grows.

**Sized by the pm, 2026-12-30: 0.17, candidate 1, built in one round with RM809.** Per row is right: RM118's *every* judged the author, and the
count is read as evidence for each row. The pinning test changes on purpose.

- **A piece of the title is counted apart from the whole title,** on whole words only. The warning gives both numbers: how many quotes are the title, and how
  many are words from it. For the second it says only that a match proves nothing, because a genuine short passage can be one.
- **One warning a module, one code,** since the remedy is the same: quote the passage the claim rests on. Never a refusal, `--strict` included.
- **A regex-only row** is left out of the count and said to be unjudged. **An empty `title`** is unknown, and is said as such.
- **`title` stays outside `literature_signature`:** PubMed corrects titles, and a corrected title is no change to the module.
- **A DOI-only citation** gets the enricher's half here; the stored half waits for RM358.

**Built (2027-01-01, on the `0.17` branch).** The pass saves `title` from the same PubMed summary
even when the full-text request fails. Both tiers compare per study row and separate whole
titles from whole-word excerpts, with missing titles and regex-only
rows unjudged. The compiler warns once under `quote_is_title`. DOI-only titles are compared during
enrichment and have no stored row.

**Built (2027-01-02, on the `0.17` branch).** The comparison strips markup and compares letters and
digits, retaining word boundaries for excerpts. Unknown titles get `quote_title_unknown`.
A PMID PubMed lacks gets neither title warning. DOI-only titles still have no stored row.

**Residuals** RM819, parked with RM358 until DOI-only citations have stored rows for offline title comparison.

## RM811 — a row that says "protective" and "pathogenic" at once compiles with no word about it

**Severity** medium · **Status** open — **a minor, decided: 0.17** (found by the pm, 2026-12-31, planting errors for a grant proposal; sized the same day) · **Owner** compiler (a check in `table_checks`), format (one or two warning codes) · *related* `@clinsig-never-escalates`, `@absent-is-not-different`, `@warning-code-names-the-finding`

**What happens.** One cell was reversed at a time in copies of 27 reference examples: `state` or `direction` between risk and protective, `clin_sig` between
pathogenic and benign. Of 146 such edits, `validate --strict` reported none. With `enrich` online, ClinVar's cross-check caught 32, all in `clin_sig`.

**The check.** A row whose own cells disagree about the sign: `state` against `direction`, `clin_sig` against either, `clin_sig` against the `pathogenic` and
`benign` booleans. It would report 105 of the 146.

**What it costs in false findings, measured.** No finding on the 473 rows of the unchanged examples that carry one of the three columns. In 252 distinct
tables on this machine (this repository's `data/`, just-module-creator, just-dna-lite, longevity-loci), 12 of 1,044,411 rows: 7 with `state` against
`direction`, 5 with a risk sign beside `benign`. Whether those 12 are mistakes was not checked.

**Decided.**

- **A warning in both modes, never an error.** The `clin_sig` half can be true: a variant pathogenic for one trait may protect against another, as sickle-cell
  carriers against malaria. The message says so.
- **Two findings, two codes:** `state` against `direction` is one author giving two answers to one question; `clin_sig` against the sign may be two traits.
- **Only cells that are stated on both sides are compared.** `neutral`, `unknown`, `contested` and an empty cell take no part, and nothing is filled.
- **It runs on every table that carries two of the columns**, by a walk over the models, never a list.

**Built (2027-01-01, on the `0.17` branch).** The shared preflight walks authored table models and warns once per table and reason,
with affected row counts and examples. `state_direction_disagree` compares the two effect cells. `clin_sig_opposite_sign` compares
the clinical call with each stated effect and affirmative legacy flag. Neither warning escalates under `strict`, fills a cell or
changes the ClinVar cross-check. The unchanged examples give neither warning. The check cannot judge a lone sign.

**Built (2027-01-02, on the `0.17` branch).** Both warnings cite the loaded row's CSV line, counting the header
and rejected records. The comparison still requires two stated signs.

**Residuals** The 41 reversals on rows with only one sign remain beyond an offline check, as decided. No new item.

## RM812 — at a mirrored site with a further unwitnessed ALT, the insertion reads `unplaced` though both stated events are witnessed

**Severity** low · **Status** open — **a minor, parked** (a residual of RM674, `docs/proposals/PROPOSAL_0_17.md` § 4; the pm, 2027-01-01: its own item, unparks when a real module states only the shared alleles at such a site) · **Owner** enricher (`placement.compare_placements`) · *related* RM674, RM449, RM533

**What is wrong.** At rs746071566 the witnesses hold `A>M` and `M>A`, and Ensembl's insertion locus is `A>M,L` with `L`
witnessed by nothing, so the insertion's verdict is `unplaced` and a module stating only `A` and `M` is filled on the
deletion alone, where RM449's rule for two witnessed events would fill both and warn. This is what RM674 asked for as
filed; RM674's decided design (the proposal's § 2) does not include it.

**Why it is parked.** A trial reading the insertion's verdict over the stated alleles alone fills each row on both
events with the 30 pairs and 12 triples still passing, but it needs a derived column carrying which ALTs were
witnessed, and it changes what 6,565 real sites compile to, from one row to two opposite ones. No module in hand has
such a site and nobody has reported one.

**Gate.** A real module that states only the shared alleles at a site with a further, unwitnessed ALT. It can be met
without shipping this: such a module shows itself by `rsid_genotype_reads_as_two_events`.

## RM813 — the ClinPGx oversized-field test depends on the process-wide CSV field limit an earlier test left behind

**Severity** low · **Status** open — **a patch, decided: 0.16.1**, built on `main` and open until the 0.16.1 cut (the lead, 2027-01-01; sized by the pm, 2027-01-01; a residual of RM808's second pass, the lead, 2027-01-01) · **Owner** enricher tests · *related* RM808

**What is wrong.** RM808's second build saw one ClinPGx test about an oversized CSV field fail once in a parallel run of
the reference-example tests and pass in all ten tests of its file run serially. `csv.field_size_limit` is
process-wide, so a test that builds a snapshot first and raises the limit changes what a later test in the same
worker observes. Which test fails depends on how xdist distributes the files.

**Repair.** The test sets the limit it asserts against (and restores it) through a fixture, so its outcome does not
depend on the worker's history. Reproduce it first by running the snapshot-building test and this one in one process
in that order.

**Built (the lead, 2027-01-01).** The case is `test_projection_uses_the_callers_error[False-clinpgx]` in
`enricher/tests/test_draft_read_errors.py`, and the order was the reverse of the one guessed above: the case damages
the table at the limit in force and then builds the snapshot itself, which raises the limit, so it passed only where
an earlier test had raised it already. Run alone in a fresh process it failed; with the file's autouse fixture, which
sets the builder's limit and restores the previous one, it passes alone and the file's ten tests pass together.

**Residuals** none

## RM814 — three document links point at headings that moved: RM789's worksheet, and the archived suggestions naming RM84 and RM16

**Severity** low · **Status** open — **a patch, decided: 0.16.1**, built on `main` and open until the 0.16.1 cut (the lead, 2027-01-01; sized by the pm, 2027-01-01; a residual of RM808's second pass, the lead, 2027-01-01) · **Owner** docs · *related* RM808, RM789, RM84, RM16

**What is wrong.** The strict documentation build reports three unresolved anchors, as notices rather than failures:
the RM789 index row links a worksheet heading by a slug the rendered heading does not have, and two archived consumer
suggestions link RM84 and RM16 at entries that now live in `ROADMAP_0_16.md` and `ROADMAP.md`.

**Repair.** Point each link at the heading as rendered, and find out why `schema/tests/test_doc_links.py` does not
catch them (an anchor the link test cannot see is the finding, if so). Found at the 0.16.0 cut (the lead,
2027-01-01): for RM789 the two sluggers differ. The heading holds `<dimension>`, which the link test's GitHub-style slug
keeps as `dimension` and the site's slug drops, so the link as written passes the test and fails on the site, and the
link as rendered does the reverse. A heading without the angle brackets satisfies both.

**Built (the lead, 2027-01-01).** One link of the three was repaired. RM789's heading now says `dimension` without
the angle brackets, and its index row links the new anchor, which the link test and the site compute alike. The
other two are left as they are, on purpose: both sit below the `<!-- triaged: … -->` marker of S-items in
`docs/history/CONSUMER_SUGGESTIONS_HISTORY_0_6.md`, which is the consumer's report kept as written, and
`schema/tests/test_doc_links.py` exempts those lines by design (`_verbatim_lines`; its first test needs a dead anchor
there to stay demonstrable). So the link test was not blind to them, and the strict build's two remaining notices are
expected.

**Residuals** none

## RM815 — how many real quote misses the archive reader settles is unmeasured: the S290 archives were never run through it

**Severity** low · **Status** open — **a patch, decided: a probe before 0.17's cut** (a residual of RM774, the lead, 2027-01-01, filed at the 0.16.0 cut; sized by the pm the same day: a measurement, no build) · **Owner** enricher (`literature`, `_SupplementReport`) · *related* RM774, RM670, RM767

**What is missing.** RM774 (0.16) searches one level of publisher archives for a quote. Its build says it "did not
measure how many real misses this settles": the local sample of the S290 articles (outside the repository,
`/data/just-dna-repro/s290/`) held the listings and not the archive bytes, so the reader was exercised on
fixtures and on no real publisher archive.

**Measure.** Once the local sample includes the archive bytes, run the 0.16 reader over the S290 archives and report,
per article: the files read, the files named as unread and why (the 200-file cap, the allowance, a deeper archive, an
unreadable member), and the quotes found inside an archive. A miss the reader settles wrongly is a defect and its
own item; a cap that real archives reach is a finding for the pm, since the cap was chosen and not measured.

**Nothing to build** unless the measurement shows a defect.

**Sized, the pm, 2027-01-01.** "Once the sample includes the archive bytes" waits on nobody, so fetching them is the first step: the 0.16 reader downloads them itself, over the articles the S290 listing shows to hold an archive, within the existing rate limits. Bytes stay outside the repository, and the counts go in `docs/probes/`. It is done beside 0.17's literature items (RM800 to RM804), since a cap that real archives reach changes RM801's budget, and before RM801 is built.

**How it is run, the pm, 2027-01-01.** Two sets, because the S290 sample holds no quotes of ours, so it can measure the limits and not the misses.

1. **The misses.** Every article cited with a quote in `reference_examples/` whose listing in PMC's store holds an archive (2 of the 51 cited on
   2026-12-29). Run the pass with archives read and with them left unread; report each quote whose verdict differs, and check each by eye. If
   there are none, that is the result.
2. **The limits.** The articles of `survey_lib.py`'s F1000Research, Wellcome Open Research and "genetics, 2024" sets that hold an archive, asked for
   a phrase that none contains, so that nothing stops early. Per article: files read; files unread and why; bytes; seconds
   downloading; seconds reading, by file type.

**Source and bounds.** PMC's open-data store only, through the reader of `build/017-reader`, three requests at a time, one reading process at nice
18. Bytes go under `/data/just-dna-repro/s290/`, never in the repository; stop at 20 GB and report what was covered. The counts go in
`docs/probes/S290_ARCHIVES.md`, with the article ids.

**What the numbers decide, so that RM801 need not wait for the pm.** Its reading budget an article is twice the slowest article of set 2, rounded up to a whole
minute, and not under 2 minutes. Its download deadline an article stays at `supplement_seconds` if the slowest article finishes in half of it. It
comes back to the pm when the budget would pass 10 minutes, the download rule fails, or any article reaches the 200-file cap.
An archive read wrongly is its own item.

**Measured (the lead, 2027-01-01).** The probe is `docs/probes/S290_ARCHIVES.md` (on `build/017-s290`, `3aa1a280`, until
it merges with the reader's branch); bytes and scripts are under `/data/just-dna-repro/s290/rm815/` (1.02 GB).
Set 1 is empty: the two cited articles with an archive carry no quote, and the six quoted citations run both ways gave
the same verdicts. Set 2: all 118 articles holding an archive were read to the end (469 archives, 549 files), none
read wrongly by name and size. The slowest article read in 37.6 s at worst, so **RM801's reading budget is 2 minutes**;
the slowest download was 8.9 s against half of `supplement_seconds` (150 s), **so the download rule holds, for PMC's
store** (Europe PMC's archive route was outside the bound and was not timed); **no article reached the 200-file cap**
(28 at most). None of the three conditions returns it to the pm. What real archives do reach is the 100 MB allowance:
18 articles had files left unread for it, and 39 archives in 15 articles were never downloaded. Two defects beside the
question, both in the article-body reader: RM820 and RM821.

**Residuals** RM820 · RM821

## RM816 — two strict refusals of a respelled coordinate name no cause or no command

**Severity** low · **Status** open — **a minor, decided: 0.17** (found by the lead at the 0.16.0 cut, 2027-01-01; sized by the pm the same day: words only) · **Owner** compiler (`resolution._verify`, the strict refusal beside `rsid_coordinate_disagrees`) · *related* RM808, RM747, RM783

**What is wrong.** Each refusal is right. The author is not told what to do about it:

- **A blank row beside a wrong one.** At rs761191455, a first `variants.csv` row leaves `alts` blank and a second states a wrong ALT at the same coordinate. Both rows are refused. The second row's text says to correct its ALT; the blank row's text is the generic one, so its author looks for a fault in a row that has none.
- **A table with no verdict at all.** When `authored_event` and `judged_coordinate` are both blank in `resolution.csv`, the refusal does not mention `enrich --rederive`, which is what records the verdict. The sentence exists and is guarded by "some locus has a `judged_coordinate`", which is false here.

**Repair, as sized.** One sentence in each case, in the strict refusal alone: the blank row names the sibling row whose ALT was judged a different event, and a table with no verdict names `enrich --rederive`, then the condition RM808 settled (if the refusal is still there after re-deriving, correct the ALT or the coordinate). No verdict, no code and no best-effort warning changes. First establish which cases reach the second text with a reference that cannot judge at all, since re-deriving does not help there and the sentence must not promise it.

**Tests.** Both cases refused with the new words before and after `--rederive`, and the reviewer's 108-case matrix keeps its outcomes.

**Built (2027-01-01, on the `0.17` branch).** The strict text names the sibling's ALT only when a different-event
verdict binds it at this coordinate. With no verdict, it gives `enrich --rederive` conditionally and the
correction for a persistent disagreement. The recorded NUDT15 window gives a verdict where a run without
those bases returns `undecided`. No verdict, code or best-effort warning changed.

**Built (2027-01-02, on the `0.17` branch).** The strict refusal now covers bare judgements, overlapping ALT lists
and a blank ALT under a verdict for another coordinate. It says when to re-derive and when to correct
the coordinate or allele. No judgement or best-effort text changed.

**Residuals** none.

## RM817 — a quote digest is over the distinct locators, so a change in how often one repeats, or in which quote and regex share a row, keeps the old verdict

**Severity** low · **Status** open — **a minor, decided: 0.17** (a residual of RM809's build, the lead, 2027-01-01; sized by the pm the same day) · **Owner** enricher (`literature`) + format (`quote_digest`) · *related* RM809, RM277

**What happens.** RM809's digest in `literature.csv` is over a citation's sorted, distinct locators, as decided, so that row order and a repeated row ask nothing again. Two edits therefore leave both the count and the digest unchanged and keep the stored verdict: a repeated locator redistributed (one quote on two rows becoming two other rows' repeat, the total the same), and a quote and a regex that shared one study row now sitting on two rows, or the reverse. Neither changes which passages were searched for, which is why RM809 left them; the second changes which row a hit settles.

**Proposed.** Measure first whether either occurs in the curated modules. If so, digest the multiset, or the row pairing, and say what that costs in refetches.

**Sized, the pm, 2027-01-01: 0.17, on RM809's branch before it merges.** The digest becomes one over the study rows: each row's (normalised
quote, regex) pair, sorted, repeats kept. Measured offline over 333 local copies of modules that quote (many are runs of one module, so the
counts say that it occurs, not how often): of 828 citations 156 repeat a locator and 57 repeat one beside a different one, which is where
a redistribution can hide; 4 rows carry both a quote and a regex. It costs no refetch that is not already made: `quotes_authored` counts rows,
so a repeated or dropped row already asks again, and row order still asks nothing. It is done now because no release carries the column yet;
changing the digest later would make every stored one stale at once. Acceptance: both edits above are refetched; rows swapped are not; a second
run asks nothing.

**Built (2027-01-01, on the `0.17` branch).** The digest now sorts one pair per study row
with a locator, keeping repeats, normalising the quote and preserving the regex verbatim.
Redistributing repeats or splitting or joining a pair triggers a fresh lookup. Row order
and literal spacing cost no lookup. No released pin needs migration.

**Built (2027-01-02, on the `0.17` branch).** Both tiers use the same currency test, including for
a completed search with no verdict. Neither the locator spelling nor the digest changed.

**Residuals** none.

## RM818 — the manifest's quote coverage counts a stale pin's stored counters as current

**Severity** low · **Status** open — **a minor, decided: 0.17** (a residual of RM809's build, the lead, 2027-01-01; sized by the pm the same day) · **Owner** compiler (the manifest's quote coverage) · *related* RM809, RM119

**What happens.** When a row of `literature.csv` carries a digest that no longer matches the quotes in `studies.csv`, or none, the compiler warns (`quote_counter_stale`) and says to treat its verdicts as unexamined. The manifest's quote coverage is still computed from the stored `quotes_found`, so a reader of the manifest alone sees the old coverage.

**Proposed.** The coverage a manifest publishes leaves out a citation whose digest is stale or missing, and says how many were left out. It changes a published number for modules whose sidecar predates 0.17, so it needs its line in the upgrade note and a derivation record.

**Sized, the pm, 2027-01-01: 0.17, with RM809.** The compiler's warning, the enricher's offline answer and the manifest then say one thing of one
citation: not examined.

- A citation whose count disagrees with `studies.csv`, or whose digest is stale or missing, adds its quotes to `quotes_authored` and nothing to
  `quotes_checked` or `quotes_found`. It is never counted as a miss.
- **No new field for how many were left out:** `quotes_authored - quotes_checked` is already defined as the unsettled ones, and the warning names them.
- **What an operator sees:** a module whose `literature.csv` predates 0.17 publishes a coverage of zero checked quotes when it is recompiled before
  one online literature run, and the full figure after it. The upgrade note says so, with the command. It is a corrected derivation (P3),
  so it has its derivation record; no published module changes until it is recompiled.
- *Rejected:* leaving out only a stale digest and counting a missing one. A missing digest is unknown, and unknown is withheld here; it would also
  have the manifest contradict the warning printed beside it.

**Built (2027-01-01, on the `0.17` branch).** The manifest counts authored quotes from
`studies.csv` and applies the same count and digest check as `quote_counter_stale`. Missing
or stale pins contribute no checked or found quotes. One online pass restores the coverage
the retrieved texts settle. No new field was added. The cut records the corrected derivation.

**Built (2027-01-02, on the `0.17` branch).** An existing literature table now draws `quote_counter_stale`
for missing quoted PMIDs. Corrected verdicts count only with their own current overlay digest.
The pass reports differing manifest totals without writing corrections into the pin.
No manifest field was added.

**Residuals** none.

## RM819 — a title found for a DOI-only citation is compared online and stored nowhere, so the compiler cannot compare it

**Severity** low · **Status** open — **a minor, parked** (with RM358, which builds it; a residual of RM810's build, the lead, 2027-01-01; sized by the pm the same day) · **Owner** enricher (`literature`) + format (`LiteratureRow`) · *related* RM810, RM358

**What happens.** RM810 stores an article's title in `literature.csv`, whose rows are keyed by PMID. A citation with a DOI and no PMID has no row there, so its title is compared with its quotes during the online pass and is gone afterwards: the compiler's `quote_is_title` check cannot see it.

**Proposed.** When RM358 gives DOI-only citations a stored row, carry the title on it and let the compiler's comparison read it.

**Sized, the pm, 2027-01-01: part of RM358, no build of its own.** The title needs the row RM358 would add, and the online pass already makes this
comparison and warns, so what is missing is the offline half alone. It unparks with RM358, whose gate can be met without either shipping: a module
that reaches compile with a DOI-only citation a check needs pinned.

## RM820 — a quote that crosses inline markup is searched with a space the page does not have, and the miss can be settled as absent

**Severity** medium · **Status** open — **a minor, decided: 0.17** (found by RM815's measurement, the lead, 2027-01-01; sized by the pm, 2027-01-02, after a measurement) · **Owner** enricher (`literature._jats_article`) · *related* RM815, RM119, `@quote-attestation`

**What happens.** The article body is built from the JATS by joining text with a space at every tag. A quote copied from the page has no space there. Reproduced on PMC's own XML (the probe `docs/probes/S290_ARCHIVES.md` § 6.2, on the `build/017-s290` branch until it merges): in PMC5764389 `(Table <xref>1</xref>) were` is searched as `(Table 1 ) were`, so the verbatim quote `(Table 1) were` is not found; in PMC7366647 `<italic>N</italic><sub>cases</sub>` is searched as `N cases` against the quote `Ncases`.

**Why it matters.** Where every supplement of the article was read, the search counts as complete and the miss is settled: a quote that is in the paper is recorded as absent from it. That is the one answer the pass must never give wrongly.

**Measured (the pm, 2027-01-02).** Every distinct (PubMed id, quote) pair in the `studies.csv` files of this machine's repositories (615 files,
copies and fixtures among them, so this is no sample of published modules) was searched in the JATS body from PMC's store: 1,923 pairs on 135 articles.

| Found in the body | Pairs |
|---|---|
| under both spellings | 187 |
| only with inline elements joined without a space: **missed today** | **77** |
| only with today's space at every tag | 20 |
| under neither, but with white space left out of both sides: **missed today** | **5** |
| not in the body at all (mostly rows of supplement tables) | 1,634 |

So 82 of the 289 quotes that are in a body, 28 %, are missed today. **Joining inline elements alone would lose 20 that are found today**: they were
copied from text spelled with the spaces (`in HFE , with`). Leaving white space out invents nothing that was seen: each quote searched in 25
articles it does not cite (48,075 trials, run twice with different draws) was found there and not by the two spellings 16 and 11 times. All 11 of the second run, and the six printed of the
first, are a paper's title, standing in the other article's reference list. Scripts and bodies: `/data/just-dna-repro/rm820/`.

**Decided.** A quote is in an article's body when it is there **with all white space left out of both sides**, case folded as today. It is one comparison and it covers all four
found rows. It applies to every article body (JATS, BioC, a preprint's JATS); a quote's search in a supplement stays as it is, unmeasured. A regex cannot be
compared so: it runs over the body with inline elements joined, then over today's text, and matches if either does, each run under the usual time limit. An unknown element counts as a block.
`normalized_quote` does not change, since RM809's digest is made with it.

**Amended the same night, after review round 1 (reader class 4): the rule above is replaced.** White space left out of both sides also finds a wrong number in the quote's own
article: `OR 2.13` in the cells `2.1 | 3.4`, `1.51` in `1.5` with the citation `12` in superscript. The trials above searched other articles and could not show it. So **the comparison
still leaves white space out, and a hit then counts only if no join or split is suspect**. Three outcomes: a clean hit is *found*; only suspect hits is **not settled** (unchecked, never absent, never found); no
hit at all is *absent*. Between two neighbouring characters of the quote, in the place the hit has in the article, a join or split is suspect when:

| The article has between them | The quote has | Suspect when the two characters are |
|---|---|---|
| white space or a block's edge (cell, paragraph) | nothing | both letters or digits, or parts of a number |
| only an inline tag | nothing | both digits |
| nothing | white space | both letters or digits, or parts of a number |

Parts of a number are two characters out of digits, `.` and `,`, at least one a digit. Every occurrence is tried before the answer is *not settled*.

| Run by the pm on the same 135 articles | 0.16 | White space left out | This rule |
|---|---|---|---|
| the 289 quotes that are in their article: found | 207 | 289 | **288**, and 1 not settled |
| 54,000 wrong numbers (up to 40 three-word passages an article that end in a digit, each with one digit added): found | 25 | 1,737 | **28** |

The 28 are numbers that do stand elsewhere in the article, 27 of them found with the joined spelling alone; the other was not looked into. The script is `rule.py` beside the others. A body that came as plain text (BioC, a client
with its own `fetch_fulltext`) has no tags, so only its white space is judged, and **a regex miss on such a body stays unchecked**, since the joined spelling could not be tried.

**The sign, added after review round 2 (class 7).** The table says nothing of a minus sign, so `-0.5 per allele` was found in `0.2 - 0.5 per allele`, and the range `0.2-0.5` in the cells `0.2 | -0.5`. One more rule, for a sign
(`-`, `−`, `–`, `‐`, `‑`, `－`, `+`; not `±`) that stands before a digit, or before `.` and a digit:

- Where the space before or after the sign is the same in the quote and in the article, nothing changes. An inline tag alone is no difference, so `10<sup>-5</sup>` matches `10-5` and `10 -5`. The space before a sign that opens the quote is taken as the article's.
- Where it differs, the hit is suspect unless the sign **has the same role in both**. It is a *minus or a range* when a letter, a digit, `)`, `]` or `%` stands before it, white space aside, unless there is space before the sign and none after. In every other case it makes the number *negative*. A sign that opens the quote is negative.

So `0.2 - 0.5` and `0.2-0.5` are one range, `β = - 0.5` and `β = -0.5` one number, and `0.2 -0.5` is neither.

| Run by the pm on the same 135 articles: found | Tried | 0.16 | The table above | With the sign rule |
|---|---|---|---|---|
| the 289 quotes that are in their article | 289 | 207 | 288 | **288** |
| wrong: `a - b` quoted as `-b` | 2,618 | 8 | 2,618 | **9** |
| wrong: `a -b` quoted as `a-b` | 979 | 0 | 979 | **5** |
| `a-b` quoted as `a -b`, wrong unless a tag stands there | 7,961 | 1,106 | 7,954 | **1,465** |
| right: `a - b` as `a-b` | 2,567 | 11 | 2,567 | 2,567 |
| right: `a-b` as `a - b` | 7,961 | 405 | 7,954 | 6,887 |
| right: a negative number after `=`, `<`, `>`, `:` or `(`, with and without the space | 537 | 2 | 537 | 537 |

The 54,000 wrong numbers of the last table still give 28. All 1,465 have an inline tag beside the sign in the article (`10<sup>−4</sup>` quoted as `10 −4`, a range of two linked references), which is no difference by the first point. The script is `sign_role.py` beside the others.

**Why 0.17 and no patch.** A settled miss is not asked again by 0.16. In 0.17 every row without RM809's digest is searched again by the next online
run, so the wrong "absent" verdicts already stored are corrected there. The two must ship together.

**Tests.** The two articles above, one quote of each of the four found rows, and a quote with one changed digit, which must stay not found.

**Built (2027-01-02, on the `0.17` branch).** Literal searches of PMC, BioC and preprint bodies
fold case and leave out all whitespace on both sides. Regexes try joined inline text first
and the original spaced text if needed, each under its own time limit. Abstracts, supplement
documents and the spelling used for RM809's digest keep their earlier rules.

**Built (2027-01-02, on the `0.17` branch).** The amended comparison checks each occurrence for
suspect joins and splits. Only suspect matches leave a quote unchecked, and a regex
or supplement hit can still settle it. JATS retains both regex spellings with a wider
inline list. A plain body supplies only whitespace boundaries and cannot settle a regex
miss. The digest, refresh loop, abstract and supplement comparisons are unchanged.

**Built (2027-01-02, on the `0.17` branch).** The reader checks the role of a sign before a number
when the spacing differs. Inline tags alone leave the match intact. The digest spelling,
regexes and supplement search are unchanged. The BioC regex expectation already withholds
the count.

**Residuals** none.

## RM821 — a licence or accession link inside a supplement's markup is taken for a supplement file, so a complete search reads as incomplete

**Severity** low · **Status** open — **a minor, decided: 0.17** (found by RM815's measurement, the lead, 2027-01-01; sized by the pm, 2027-01-02) · **Owner** enricher (`literature._jats_article`) · *related* RM815, RM767, RM803

**What happens.** `_jats_article` takes every `xlink:href` inside `<supplementary-material>` as a supplement's name. F1000Research puts the data's licence there, so `http://creativecommons.org/publicdomain/zero/1.0/` becomes a file called `1.0`; an `<ext-link>` to a DOI or an accession does the same, and three articles carry an unfilled template, `${data-license-link}`. PMC's store has no such file, so the pass asks Europe PMC for its archive and names the file unread. Measured in `docs/probes/S290_ARCHIVES.md` § 6.1 (on the `build/017-s290` branch until it merges): 53 of 80 F1000Research articles, none of the other 38; in 12 of the 53 it is the only gap, so it alone keeps a miss open and costs one archive request.

**The direction of the error is the safe one:** a verdict is withheld, never wrong.

**Decided.** Leave out a link on a `license` element, or on anything inside `permissions`, and nothing else. **An `ext-link` stays a name that was not read**: in two of the
three articles with one to a URL it is a DOI of the article's own data (`dx.doi.org/10.5256/f1000research…`), so dropping it would settle a miss that is open. Counted on the 124 article files of the probe: `license` holds
63 of the 77 links that are not a `media` file, in 51 files. An `ext-link` holds the other 14, in 5. Of the 135 other cited articles read for RM820, none has either.

**Built (2027-01-02, on the `0.17` branch).** Both kinds of JATS supplement still count as
positive evidence. The file list omits links on `license` or inside `permissions` only.
It keeps media and external data links in document order and makes no exception by URL.

**Residuals** none.

## RM822 — the download deadline an article was measured on PMC's store only; Europe PMC's archive route was never timed

**Severity** low · **Status** open — **a patch, decided: a probe beside 0.17, which does not wait for it** (a residual of RM801's build and of RM815's measurement, the lead, 2027-01-01; sized by the pm, 2027-01-02) · **Owner** enricher (`literature`, `supplement_seconds`) · *related* RM801, RM815, RM803

**What is missing.** RM801 gives an article one download deadline, `supplement_seconds` (300 s), shared by the store's listing, its objects and Europe PMC's archive. RM815 measured the store alone (the slowest article: 8.9 s): its bounds excluded Europe PMC, whose archive the pass would have asked for in 53 of the 118 articles. An archive is one request for all of an article's files, so its time is not bounded by what the store showed.

**Measure.** Time Europe PMC's archive for the same 118 articles, within its rate limits, and say whether the slowest finishes in half of `supplement_seconds`, the rule RM815 applied to the store. If it does not, the deadline becomes twice
the slowest article, rounded up to a minute. It returns to the pm past 10 minutes, or when more than one article in ten gets no answer.

**Bounds (the pm, 2027-01-02).** One request at a time, 20 GB, bytes under `/data/just-dna-repro/s290/`, the counts in the same probe. Europe PMC's `fullTextXML` answered 500 to one request
at about 01:20 CET on 2027-01-02, so check that the archive route answers before the run. If it is down until the cut, 0.17 ships with the deadline it has and the
known issue says so: an article out of time stays open, which is the safe direction.

**Measured once, on a degraded route (the lead, 2027-01-02, 00:23 to 02:19 UTC).** The run was stopped after 20 of the 118 articles and returns to the pm under
the rule above: two archives were still arriving at 10 minutes (9.3 MB and 10.3 MB, at 16 to 19 kB/s), and a third in a repeat. 12 archives arrived, 2 of them on the
first attempt (of those 12: median 53.5 s, slowest 116.7 s, largest 2.24 MB); 6 articles got no answer in three attempts. Of 50 requests, 25 answered 500 and 7 answered
200 with an XML body in place of an archive, 6 of them saying `Failed: HTTP error code: 429`. PMC's store and Europe PMC's search answered at their usual speed before and after,
so the link was not the cause. No archive response carried a `Content-Length`. **Nothing here sets a deadline**: the slowest article is unknown, and one night does not say what a
healthy route takes. Read in the code and not run: the client does not retry the 200 that carries the 429 text, so that article stays open, the safe direction.
Scripts, attempts and the per-article table: `/data/just-dna-repro/s290/rm822/` (`out/REPORT.md`).

**Decided (the pm, 2027-01-02).** 0.17 ships with `supplement_seconds` at 300 s and the known issue, which says that on a slow night an article's archive may not arrive in time and
its misses then stay open. A longer deadline would not have helped: the two slow archives were not done at 600 s either. **Time it once more, on or after Monday 2027-01-04**,
started only if five of the 118 archives in a row arrive at the first attempt, and stopped at the third article that gets no answer. The same rule reads its numbers. If that start check fails, or the run is
stopped, nothing is tried again before the cut and this entry stays open for 0.19. **A 200 whose body says 429 is to be retried as a 429 is**: for 0.19, in this entry, as it only leaves more articles open.

## RM823 — an input file that cannot be read raises a bare `PermissionError` from `validate` and `compile`

**Severity** low · **Status** open — **a minor, decided: 0.19** (0.17's review round 1, checks class 3; placed by the pm, 2027-01-02) · **Owner** compiler (the load sites) · *related* RM793, RM768

**What happens.** With `module_spec.yaml`, an authored CSV or a derived CSV at mode 0, `validate_spec` and `compile_module` both raise `PermissionError` instead of returning a refusal. The readme, the logo and `provenance.json` give a coded one. Nothing is written before the error, so no partial output is left; that half, for `verification.json` and a named log file, is fixed in 0.17 under RM793. Run by the reviewer on six reference examples. It is in 0.16 and before, and rare.

**Decided.** One readable-file check at the load sites, for every input the two commands open, with the error code RM793 added (`file_unreadable`) and the file's name in the message.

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
| **RM309** — a `state` its own conclusion negates (filed 2026-09-28) | met 2026-12-25: the precision was measured, and the item is canceled | **Closed.** No real finding on the published modules. |
| **RM388** — placement readers bypass `usable_loci` (parked 2026-11-05) | a real table reaching compile with a row off the module's build or a `not_found` row with coordinates | **Sound.** Anyone who hand-writes or merges a `resolution.csv` can produce one today; nothing needs the fix to exist first. |
| **RM390** — the enricher does not say what compile will refuse (parked 2026-11-05) | an author reporting an `enrich` that passed and a `compile --strict` that refused | **Sound.** The refusal already fires at compile, so the report can come in through `Sn` today. |
| **RM261** — strip comments from the enricher wheel (parked 2026-11-05) | the wheel's size becomes a reported problem, or the packaging is reworked | **Sound.** Anyone installing the wheel can report its size today. |
| **RM248** — a declarative report schema (parked 2026-11-05) | a consumer asks for a report a module cannot declare | **Sound.** The renderer holding the problem (just-dna-lite) exists; it would describe a report, not our schema. |
| **RM181** — a moved digest says nothing about what moved (parked 2026-11-05) | a consumer reports a moved `artifact.digest` the signatures could not explain, or the 1.0 hash-family review | **Sound.** Digests move today. |
| **RM188** — the competitor survey (parked 2026-11-05) | the maintainer names competitor parity as a minor's zone | **Sound, and not this kind of gate.** A decision, available any day. |
| **RM237** — a recurrent-CNV region has nowhere to be written (parked 2026-11-05) | an author wants to write a recurrent-CNV region and cannot | **Sound on the looser reading**, as RM28's tail: an author saying *"I want to write this and cannot"*. |
| **RM240** — the ClawBio nutrition panel in the corpus (parked 2026-11-05) | the corpus is asked for a nutrigenomics example, or RM188 unparks | **Sound.** The translation is already run. |
| **RM281** — `clinicalVariants.zip` unread (parked 2026-11-05) | an author needs a row that archive carries and `summaryAnnotations.zip` does not | **Sound.** Both archives are public today. |
| **RM282** — the PGx lane has one licence class (parked 2026-11-05) | met 2026-12-25: the survey ran, and the item is canceled | **Closed.** CPIC states CC0 (RM721); the FDA's table is RM722. |
| **RM722** — the FDA's pharmacogenetic table unread (parked 2026-12-25) | an author asks for the regulator's own statement as a source, or the maintainer names the zone | **Sound.** The table is public today. |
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
| **RM637** — a hand-placed coordinate-only haplotype row reads as a copied one after reverse (parked 2026-12-23) | a module places such a site by hand | **Sound.** An author can do it today; no shipped example has. |
| **RM650** — the gene symbol in `content_signature` is hashed as spelled (parked 2026-12-23) | an HGNC symbol table readable offline in the compile path, or a consumer reporting two modules that differ only by a gene's case | **Sound.** Either can happen first. |
| **RM311** — a `gene_validity.csv` correction whose target the source has since replaced (parked 2026-12-25) | a module carries an `overrides.csv` row for `gene_validity.csv` | **Sound.** The table is overridable today; no shipped example does it. |
| **RM766** — a licence edited while a publish runs (parked 2026-12-29) | a real publish goes out with a licence its record does not describe, or the publish function is changed for another reason | **Sound.** Both can happen with the fix unbuilt. |
| **RM769** — human-only checks kept in `verification.json` after a change of species (parked 2026-12-29) | a module that states another species carries a verification record made while it read as human | **Sound.** An author can do this today, with the fix unbuilt. |
| **RM771** — condition figures with no cell yet, such as a peak age or a ratio between the sexes (parked 2026-12-29) | a reader wants to draw one, or the curators ask for it | **Sound.** Both can happen with the rest unbuilt: a `note` carries the figure meanwhile. |
| **RM653 part 1** — a link for a one-versus-rest model (parked 2026-12-29) | somebody wants to carry a published one-versus-rest model that prints every intercept | **Sound.** Such a model can be published and asked for with the member unbuilt; the set is refused meanwhile, never read wrongly. |
| **RM772** — a non-human deletion's bases past the anchor are not compared with the assembly (parked 2026-12-29) | one is found placed with a REF that differs from the assembly past its anchor base, or the species reader is changed for another reason | **Sound.** Such a placement can be found today by comparing a written row with the assembly, with the check unbuilt. |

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
