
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
- **[ROADMAP_0_15.md](ROADMAP_0_15.md)** — items legal in a minor, each waiting on a design question, a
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

**Status:** **0.14.1 is the latest release**: all three packages at `0.14.1`, published and tagged on 2026-12-25, hours
after 0.14.0. `0.15`, a fix minor, is open on its own branch ([ROADMAP_0_15.md](ROADMAP_0_15.md)). What a consumer
checks and changes is [INTEGRATION_0_15.md](INTEGRATION_0_15.md); every cut since the ones below has its entry in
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
[ROADMAP_0_15.md](ROADMAP_0_15.md) / [ROADMAP_1_0.md](ROADMAP_1_0.md) hold the deferred items.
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

**Severity** low · **Status** open — **a patch, decided: 0.15** (sized by the pm, 2026-12-25; it moves the `mitomap` lane's `clin_sig`, so it waits for a minor's lane rebuild); the anchoring pass shipped as RM293 ·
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

**Decided (the pm, 2026-12-25):**

1. **`VUS*` maps to `uncertain_significance`.** Measured on the local `mitomap` snapshot against ClinVar 2026-12-21
   ([MITOMAP_STATUS § 3.4](probes/MITOMAP_STATUS.md)): the star stands on every row that is both `Cfrm` and rated VUS (23 of
   23) and on no other (all 138 plain `VUS` rows are `Reported`). ClinVar's expert-panel rating of the same variant is
   uncertain significance on all 22 of them it carries. So the star marks MITOMAP's own "confirmed" beside a panel VUS;
   the class is VUS. The status cell keeps the star. `VUS+` and `VUS-`, one row each, stay withheld.
2. **The unrated misses stay counted and undrafted.** A row with no classification states nothing an author could check,
   and 388 of them would be 388 blanks to fill.

The build corrects the texts that call the star undefined (`mitomap.py`, `mitomap_draft.py`, `mitomap_miss_build.py`,
AGENT_NOTES), and the `mitomap` and `mitomap_miss` lanes are rebuilt after it.

**Built (2026-12-25, on the `0.15` branch).** The MITOMAP reader passes `VUS` to the shared
normalizer for exactly `[VUS*]`. Both rebuilt lanes retain the star and carry `uncertain_significance`.
The event join against ClinVar 2026-12-21 also matched `T3273del` after anchoring, so all starred
rows on this pair of snapshots were already in ClinVar. The fixture exercises a starred miss and
its draft. No identity-only rows were added. Unrated misses stay counted and undrafted, including
any with `[VUS+]` or `[VUS-]`.

The FAQ answer, the mtDNA drafting paragraph in `REFERENCE_EXAMPLES.md`, `CLAUDE.md`'s MITOMAP pointer, the
shared `clin_sig.py` comment and the `tri_state.feature` example, all still calling `[VUS*]` withheld, were corrected
by the lead in the same landing.

**Residuals** RM720 (the `mitomap miss` indel warning's claim that neither side of the join is left-aligned, false
since RM273, filed on `main`).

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

## RM309 — a `risk`/`protective` state whose own conclusion negates it goes unflagged

**Severity** low · **Status** open — **a patch, canceled: measured, and the rule finds no real error** (the pm, 2026-12-25) · **Owner**
compiler (`conclusion.py`) · **Motivating case** RM279's second rule, 2026-09-28, never measured ·
*related* RM279, RM308

D14 proposed two rules, and RM279 built the first. The second is a row whose `state` is `risk` or
`protective` under a conclusion that negates it: `thrombophilia` `rs1799889 G/G` carries `state: risk`
under *"…is not increased"*. A negation reader is noisier than a genotype token, since *"not associated"*
on a neutral row is correct, and *"does not reduce risk"* can support either state. **Parked on the
same gate RM279 had**, a hand-judged precision over the reporter's six curated modules plus the
registry corpus. The gate is satisfiable today, because both the corpus and the rule exist. Like
RM279 it is patch-class only as a hint, and its compile half would join RM308.

**Measured (the pm, 2026-12-25), and refused.** The rule: a `risk` row whose text negates an increase or a risk, a
`protective` row whose text negates a reduction or a protection, the negation within four words. Judged by hand, by kind
of sentence.

- **Published modules and `reference_examples/`** (nine `just-dna-seq/annotators` modules, 819,608 risk or protective
  rows): 226 hits, **none real**. 206 are one sentence in `lipidmetabolism` ("raising HDL itself has not been shown to
  protect the heart"), 20 are ClinVar's condition name "not provided" beside "Increased …".
- **The reporter's older ports**, where the finding came from (874,471 rows): 32 hits, 28 of them "not provided". Of the
  four curated ones, `rs28933981 C/C` is a wrong match ("was not detected. … decreased"); `rs6025 T/T` names another
  genotype, which RM279's shipped rule already reports; `rs383830 T/T` states a risk in one population and none in
  another; and the motivating `rs1799889 G/G` opens "may increase the risk of abdominal aortic aneurysm", so its `risk`
  is not contradicted.

A negation with no sense of what is negated cannot tell a contradiction from a qualified sentence, and a model that
could is not something the compiler runs. RM279's genotype rule keeps the one real error here.

**Residuals** none.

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

## RM282 — the PGx lane has one licence class, CC BY-SA with no sale, and nothing looks for a source outside it

**Parked, the pm (2026-11-05)**, out of `ROADMAP_0_9.md`, under the maintainer's rule that a minor takes the zones they name and nothing by default ("'Auto-next minor' was a policy when we didn't have a dedicated decision maker for this"). It reached 0.9 by the 2026-11-03 sweep that moved everything outside 0.8's scope to 0.9. **Unparks when** someone runs the survey its own gate below describes, which needs nothing built, when a scope the maintainer highlights touches it, or when the roadmap is empty.

**Severity** low · **Status** open — **a minor, canceled: the survey ran, and it is answered** (the pm, 2026-12-25), its
fix filed as RM721 and the one new source as RM722 · **Owner** enricher (source adoption) · **Motivating case** RM166's *"it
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

**The survey ran, the pm, 2026-12-25** ([PGX_SOURCE_TERMS](probes/PGX_SOURCE_TERMS.md)). CPIC states CC0 for
its content, and `CPIC_TERMS` records ClinPGx's terms in its place. RM721, in 0.15, corrects that for CPIC's own curation;
its allele definitions come from PharmVar and stay gated until someone who can says otherwise.
One independent source with usable terms is not read yet, the FDA's table (RM722, parked). Per-genotype annotations
keep a single, gated source, ClinPGx; the survey found no other among the sources it read.

**Residuals** RM721, RM722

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

## RM648 — a module has nowhere to state how heritable its trait is

**Severity** low · **Status** open — **a minor, decided: the even minor after 0.14 (0.16), candidate 2** (sized by the pm 2026-12-23: a new authored table kind, the dearest shape, asked for the night 0.14's build began; the curators keep their own table and nothing waits; 2026-12-24: the four facts of S260 and S263 below are in its scope, a `section` key, three kinds, a `caption` and a `bound`) (S248, just-module-creator's liaison seat for just-dna-curation, raised by antonkulaga on just-module-creator#15, 2026-12-23) · **Owner** format (a new table kind and its row model), compiler (its parquet and the round trip) · *related* `@rm47-bin-cites`, `@pmid-vs-pmcid`, `@an-absent-input-is-the-unknown-arm-and-a-malformed-one-is-the-refusal`, `@optional-column-legal`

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

**Asked again 2026-12-24 (S260, the forge's issue #60, the same curators), with three facts the sizing did not have.**
(1) Their table is per **report section**, one row per section and estimate, and lists the sections a row belongs to:
a module carries more than one section today, so the `section` column is needed at the start, not later. (2) They name
**three** kinds, not two: a share of the differences between people (broad sense), a share of what is inherited
(narrow sense, the SNP-based figure is one estimate of it) and a share explained by one region of the genome; the third
is a variance-explained figure for a locus, which a chart must not put on the heritability axis. The `kind` audit
(Principle 5) reads all three. (3) A `caption` written for a reader, beside the curator's `note`. They prefer a
declared schema (this entry's candidate 2) over bytes carried without one; a file placed beside the spec is not
carried at all, the silence of which is RM678.

**And a fourth, 2026-12-24 (S263, the forge's issue #62): a figure may be a limit.** A twin study reporting bone-breaking
heritability "under 20 %" is neither the point 0.20 nor the range 0 to 0.20 (a lower end the paper never wrote, which
the curators' own check refused). The shape they ask, and already write on their side: an optional `bound` column,
`at_most` or `at_least` (closed; empty is an estimate, so every row without it reads as now), carried with a single
figure; a row stating a range may not state a bound. It is property 1 of this entry carried one step further, a point,
an interval and a limit as three claims, and RM648's validator owes all three arms with a distinct refusal each.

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

**Severity** low · **Status** open — **a minor, decided: part 2 in 0.14, parts 1 and 3 in the even minor after it (0.16)** (sized by the pm 2026-12-23: the call floor is one optional column and rides the `meta.csv` lane; no published model in hand can use the other two) · proposed (a new `link` member, an optional `meta.csv` column, and a per-class reference statistic; a feature, so an even minor; the pm sizes which) (S251, antonkulaga on [dna-seq/just-dna-compiler#55](https://github.com/dna-seq/just-dna-compiler/issues/55), 2026-12-23, for just-dna-curation) · **Owner** format (`scoring`, `MetaRow`), compiler (the model checks and the round trip) · *related* RM542, `@vocabulary-on-field`, `@optional-column-legal`, `@field-description-is-a-claim`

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

**Residuals** none for part 2.









## RM660 — `draft_model_terms` reads a class (multinomial) model only from a wide table; a supplement printing one class, variant and coefficient per row cannot be drafted

**Severity** low · **Status** open — **a minor, decided: 0.16** (sized by the pm 2026-12-24: nothing published waits on it, and the wide table covers the models drafted so far; RM620's residual, filed by the lead at its landing on 0.14, 2026-12-23) · **Owner** enricher (`draft_model_terms`, `draft-model-terms`) · *related* RM620, RM653, `@draft-appends`

**What is missing.** RM620 (0.14) drafts a class model from a supplement with one column per class: the author names the
reference class and the sign convention, a named row supplies the intercepts, and each equation reuses the packed
estimate, placement, strand and append checks. Many published class models print the same numbers long instead: one
row per (class, variant, coefficient), the intercepts as rows of their own. Such a table has to be pivoted by hand
before the drafter reads it, and the pivot is where a class or a sign gets lost.

**Wanted.** A long-table mode beside the wide one: the author names the class column, the variant column, the
coefficient column and how an intercept row is marked; the drafter builds the same equations the wide mode builds,
through the same checks, and refuses a class with no intercept row or a variant stated twice in one class. Tested
with one model drafted from both shapes, asserting the two drafts equal.

## RM670 — the supplement search reads text, CSV, TSV, XLSX and text-layer PDFs only, so a quote in a scanned page, a Word file or a nested archive stays unsettled

**Severity** low · **Status** open — **a minor, decided: 0.16** (sized by the pm 2026-12-24: the measurement first, a reader only for a class it shows blocking settled misses; a residual of RM496 half 2's build, filed by the lead 2026-12-24) · **Owner** enricher (`literature`, the supplements extra) · *related* RM496, `@quote-attestation`, `@unreachable-not-absent`

**What is missing, read on 0.14 at RM496 half 2's review round 1.** The supplement search reads UTF-8 text, CSV, TSV,
XLSX and PDFs with a text layer. Every other file is reported unread with its reason, so the article stays `fulltext`
and its misses stay unsettled: this is withholding, not a wrong answer. Two classes stay unread today: (1) PDF pages
with no text layer (scanned supplements), which would need OCR; (2) Word documents, older and macro-enabled
spreadsheets, images, and archives nested inside an archive.

**Each needs its own runtime dependency and its own licence read**, and each widens the optional extra. Measure how often
each class blocks a settled miss on a real module's citations before picking any.

**Residuals** none yet.

## RM674 — the placement witness judges a multi-ALT mirror locus whole, so a swapped allele both witnesses hold reads `unplaced`

**Severity** low · **Status** open — **a minor, decided: 0.16** (sized by the pm 2026-12-24: 0.16, allele-level verdicts; found by the review of RM533's round 3, filed by the lead 2026-12-24) · **Owner** enricher (`placement_witness.compare_placements`, RM449's settle) · *related* RM533, RM536, RM449, `@hosting-tri-state`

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

## RM675 — an `overrides.csv` row naming a table deliberately outside the overlay gets the generic "must be one of" refusal

**Severity** low · **Status** open — **a minor, decided: 0.15** (sized by the pm 2026-12-24: the fix minor, nothing waits on it; a new public registry; found by the review of RM609's round 2, filed by the lead 2026-12-24) · **Owner** format (`just_dna_format.overrides`) · *related* RM609, `@specific-rejection`, `@overlay-not-inside`

**What is wrong.** Three derived tables are kept out of `OVERRIDABLE_TABLES` on purpose: `clin_sig_authority_calls.csv`,
`ld_pairs.csv` and, from RM609's round 2 on the `0.14` branch, `gwas_summary_stats.csv`. Each has its reason, but only in
comments beside the registry (`overrides.py`), in the docs and in a hand-kept test set. An author who writes an overlay
row naming one of them gets the same refusal as a misspelled table ("table must be one of […]"), which reads as a typo
and says nothing about why the table is not the author's to correct. A generic rejection is a dead end where a specific
one is a fix (`@specific-rejection`). The class predates RM609.

**The repair proposed.** A registry of the tables deliberately outside the overlay, table → reason (shaped like
`vocab.RESERVED_NAME_REASONS`), read by the `table` validator so such a row is refused with its reason; a test that the
registry is disjoint from `OVERRIDABLE_TABLES` and that every derived table is in exactly one of the two, so the next
derived table forces the decision. The comments beside `OVERRIDABLE_TABLES` move into the registry's reasons.

**Built (2026-12-25, on the `0.15` branch).** `OverrideRow` now gives the reason from
`overrides.NON_OVERRIDABLE_TABLE_REASONS` for every excluded derived table, including
`catalog_score_terms.csv` and `sources.csv` (also spelled `licensing.csv`). The compiler tests check
that every derived CSV has exactly one overlay decision and that both validation and compilation
show the reason. No table gained an override, and unknown names keep the existing refusal.

**Residuals** none (the `VALID_ERROR_CODES` count the build found stale was corrected on 0.15 in b1636590).

## RM680 — a consumer scoring a bound model must replay its overrides by hand: the effective terms are built only by the compiler's private `_effective_terms`

**Severity** low · **Status** open — **a minor, decided: 0.15, candidate 1** (sized by the pm 2026-12-24: decided work with a new public name; just-prs has a replay of its own gated on the signature, so nothing waits and 0.14's cut is not held; S265, just-prs's lead, 2026-12-24, at v0.13.1) · **Owner** format (a public replay), compiler (`catalog_scores` calls it) · *related* `@dont-discard-computed`, `@fieldnames-from-model`, RM542

**What is missing.** A bound identity score (`catalog_score_terms.csv` plus authored overrides in `model_terms.csv`) is
published as its base terms, its overrides and `BoundScore.effective_signature`, a `fact_signature` over the terms the
score actually sums. The terms themselves are built by `just_dna_compiler.compiler.catalog_scores._effective_terms`
(private, compiler tier) and discarded. just-prs, now a consumer of `just_dna_format` (its plan's A5), must reimplement
the replay (match each override to the pristine base by locus or unplaced rsID, delete or replace per counted allele,
refuse ambiguity) and refuses to score unless its replay hashes to `effective_signature`. Every consumer that scores
writes the same code, and the signature only says when one got it wrong.

Candidates:

1. **A public replay in `just_dna_format`** (recommended): `effective_terms(base_rows, override_rows)` returning the
   effective terms and their `effective_signature`, the compiler's `_effective_terms` and `_EFFECTIVE_FIELDS` moved
   there and called by the compiler, so producer and consumer run one implementation and the signature matches by
   construction. Pure Python over the existing row models, so the format tier's dependencies do not move (Goal 2). Cost:
   a new public name, so a minor, and the replay's refusals become a public contract (their messages included).
2. **Publish the effective terms as a parquet in the artifact**, so a consumer reads them and replays nothing
   (`@dont-discard-computed`). Cost: a bound score's terms are stored twice per module, base and effective, and a
   catalog score can run to millions of rows; plus a new artifact table.
3. **Nothing; the signature is the contract.** Cost: each consumer keeps its own replay, and a disagreement is found
   only as a refusal to score.

**Downstream, 2026-12-24:** just-prs's module reader (its 031e040, f9b5756, unreleased) now replays overrides itself,
gated on `effective_signature` and `scoring_digest`, and matched ours on v0.13.1's metaprs_cad and an edited copy with
five overrides; it drops its replay once this ships.

**Built (2026-12-25, on the `0.15` branch).** `just_dna_format.catalog_scores.effective_terms` replays one
binding and returns the effective terms, their signature, the redundant edit count and the count of sites
with several counted alleles. The compiler uses that result. Replay keeps the refusal codes and messages.
No extra parquet, authored field or dependency was added.

**Residuals** none.







## RM682 — `scoring_digest` takes a row model per term, so a whole-catalog `jdf1` pass takes weeks: a frame-wise digest with the same bytes

**Severity** low · **Status** open — **a minor, decided: 0.15, a column-wise path with no new dependency** (sized by the pm 2026-12-24; S266, just-prs's lead, 2026-12-24, at v0.13.1) · **Owner** format (`pgs.scoring_digest`) · *related* RM676, `@anything-keyed-is-normalized`, `@hash-the-probe`

**Measured by the asker.** `just_dna_format.pgs.scoring_digest(rows: Sequence[CatalogScoreTermRow])` needs one
validated row model per term. On PGS000018 (1,745,179 terms) building the rows took 166 s and hashing them 440 s, at
3.0 GB RSS. just-prs means to publish `scoring_digest` beside each of its runtime rows (its plan's B3), over the PGS
Catalog's about 4.5 billion scoring rows: weeks for one publish. It will not copy the canonical-cell rules, since a copy
that drifts gives a wrong pin.

Candidates:

1. **A frame-wise digest in the format package** (the asker's): a function taking a columnar table (an Arrow table or
   a polars frame; which one, and as an optional dependency, is part of sizing, since the format tier is pydantic and
   cryptography only, Goal 2) and returning the same `jdf1:` string bit for bit, the canonical-cell rules applied per
   column; a test asserts equality with `scoring_digest` over RM676's pinned vector and a sample of real scores.
   Cost: the rules then exist twice (row-wise and column-wise) inside the format, kept equal by that test, and a
   columnar dependency must be optional or the tier grows.
2. **Make the row path fast**: build the six canonical strings without a pydantic model per term (one validator per
   column), same function, same signature. Cost: perhaps a few times faster, not the hundredfold the catalog needs,
   and still one Python object per term.
3. **Nothing; just-prs digests only the scores it publishes, lazily.** Cost: the pin it wants beside every runtime row
   is missing for most of the catalog.

**Decided, the pm (2026-12-24): between candidates 1 and 2.** A public function in the format package takes the six columns as plain
sequences, which an Arrow table or a polars frame both give, and returns the same `jdf1:`. So the format tier gains no
dependency. **Measured** on 100,000 made-up terms whose cells were already canonical: 23.0 s through the row models (4.5 s
building, 18.5 s hashing), 1.8 s straight from the columns, the same digest. That is about 13 times faster. At that rate 4.5
billion rows are roughly 22 hours of one core, and scores can be hashed in parallel.

- A cell that is not already canonical goes through the row path's own rule for that column (`cell_key`), never a second copy
  of it. The refusals are the row path's: a repeated term, a term with no key, two scores in one call.
- **Test:** equal to `scoring_digest` on RM676's vector, on real scores holding an indel, a multi-allelic site, an unplaced
  term, a zero and a negative zero, and on random dirty spellings of the same terms.

**Built (2026-12-25, on the `0.15` branch).** `pgs.scoring_digest_columns` checks one score and
build, validates the six term columns and computes the same `jdf1` pin without building row models.
It shares the locus rule, canonical keys, sorting, duplicate refusal and byte encoding with the row path.
The row API and published pins stay unchanged. No dependency or file format was added.

**Residuals** none.

## RM683 — a non-human module's enricher passes have no source: each pass is refused for a non-human species where a per-species source exists

**Severity** low · **Status** open — **a minor, decided: part 1 in 0.14, not holding the cut; part 2 in 0.16, only by wrapping sources others publish (D38)** (sized by the pm 2026-12-24, the person told and free to change it; S267, just-dna-lite's correspondence for its maintainer, 2026-12-24, on the 0.14 preview) · **Owner** enricher (per-pass source tables, new lanes) · *related* RM652, RM666, RM667, `@licensing-as-data`, `@a-cache-lane-has-three-stages-and-a-list-cannot-say-which-are-missing`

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

**Residuals** RM683 (its own parts, no new id). These are RM683's own, with no new id. (1) **0.16, after a probe of their files and
terms**: OMIA, EVA's files, MGI and Animal QTLdb. (2) The compiler's table fill is GRCh38-bound
(`resolution_skipped_cross_build`), so a compile of an enriched animal module warns and leaves the
placed rsIDs unfilled. The rows are recorded for when the fill reads another build. (3) Pairs (an
authored rsID and coordinate) are not compared with Ensembl's placement, and a coordinate-only row gets
no rsID back-filled; part 1 is rsID → place only. (4) The records say "Short variant data imported from
EVA". The row carries `ENSEMBL_TERMS` (the brief's terms constant), and EVA's own terms are unprobed
(`@a-hosts-terms-are-not-its-contents-terms`). (5) A reverse-strand mapping is withheld rather than
complemented, since the probe saw none.

## RM686 — `EnrichmentResult` carries no subject count, so the `enrich` line cannot tell a module with no subjects from one whose every position was authored

**Severity** low · **Status** open — **a minor, decided: 0.15** (sized by the pm 2026-12-24: a new field that nothing waits on; RM684's residual, 2026-12-24) · **Owner** enricher (`enrich/outcome.EnrichmentResult`, `cli.pass_commands`) · *related* RM684, `@dont-discard-computed`

**What happens.** RM684's words for a declined run say "no subject lacked an authored position", which is true both
for a module whose subjects were all placed by authored coordinates and for one with no subjects at all, because the
result does not carry how many subjects the run considered. The count is computed and discarded.

**What is wanted.** An optional `subjects` count on `EnrichmentResult` (a new public field, minor-legal), and the line
says which of the two it is.

**Built (2026-12-25, on the `0.15` branch).** All three result paths pass the count of distinct subjects
to `EnrichmentResult.subjects`. After a species decline, the `enrich` line says `no subjects` for zero,
even when a recorded row remains. An omitted count stays unknown. The flag and the resolution table
are unchanged.

**Residuals** none.

## RM687 — a study of a non-human module has no field for the breed it was measured in, so the breed travels as `population` prose

**Severity** low · **Status** open — **a minor, decided: 0.15** (the pm, 2026-12-24, D39) (S269, the forge's issue #64, raised by antonkulaga for just-dna-curation, 2026-12-24, at v0.13.1 and the merged `0.14` branch) · **Owner** format (`StudyRow`), compiler (the studies parquet, reverse, `table_checks`) · *related* RM652, RM679, RM328, `@optional-column-legal`, `@three-touch-points`, `@field-description-is-a-claim`, `@a-shared-separator-constant-is-not-a-sources-separator`, `@absent-is-not-different`

**What happens.** `StudyRow` carries `population` (free text, since 0.2.0) and `ancestry` (the 1000 Genomes
superpopulation codes, closed and multi-valued, since 0.8.0, RM328). A breed fits neither: a dog study in Collies can
only write "Collie" into `population`, where no reader can key on it. RM679 (0.14) stops `population_without_ancestry`
firing on a stated non-human species, which is right (its advice is 1000 Genomes codes), so on 0.14 nothing asks an
animal module's curator for the breed either.

**The asker's shape** (their words in S269). `breed` on the study row, free text, repeatable, no closed vocabulary:
registries disagree, a landrace is in no registry, and a mixed dog belongs to none, so a closed list forces a false
cell. On the study, not the variant row, because one row can rest on three studies in three breeds. Not shared with a
strain, an inbred line, whose rows do not generalise as a breed's do. No frequency, since most breeds have no counted
cohort. One rule of use in the field's description: a sample's breed is what its owner says, so the field is context
and never a filter; a report may say which breeds a finding was mapped in and must not hide a row on it.

**Checked here.** Legal as an optional authored column (P3, P8): an unset optional field is left out of
`content_signature` (`model_dump(exclude_none=True)`), so no published module's identity moves (`@optional-column-legal`).
Three touch points: the model, the studies parquet's row dict and schema, and reverse's field list (`@three-touch-points`).
The asker's no-frequency point needs nothing: no field here invites one.

Candidates:

1. **`breed: list[str] | None` on `StudyRow`** (recommended), free text, multi-valued as `ancestry` is, a list column in
   the studies parquet, carried by reverse. Its description states the asker's rule (context, never a filter) and that
   absent means unstated, never "any breed". A `breed` on a module whose species is human, stated or derived from a human build (RM652), warns
   (a new closed code): a contradiction an author can fix, not a refusal. Cost: one authored column; the
   separator question below.
2. **A wider `subpopulation`** for breed, strain and human sub-cohorts in one column. Cost: it mixes the claims the
   asker separates (a strain describes a line, not an animal), and a reader keying on it must parse which kind it is.
3. **Keep it in `population`, with a documented `breed:` prefix.** Cost: prose parsing, the thing the ask exists to end.

**Open for sizing.**

- **The separator.** `ancestry` splits on the shared `,;|`. Codes have no comma; breed names may (an inverted index
  spelling such as "Retriever, Labrador"; parentheses for varieties). Measure real registry spellings before choosing
  the split (`@a-shared-separator-constant-is-not-a-sources-separator`).
- **Strain** is not filed: the asker keeps it out of this field, and no one has asked for it yet. A mouse module (GRCm39
  is C57BL/6J's assembly) is where that request would come from.
- **Release.** It rides with RM652's species block; whether 0.14, whose features are being built (D37), or 0.16 is the
  pm's call.

**Sized (the pm, 2026-12-24): 0.15, candidate 1.** First placed in 0.14 by D4; moved the same evening, not started, when the
person asked for an early 0.14 (D39). It is decided work, so an odd minor takes it.

- **The separator is `|` or `;`, never a comma.** *Measured* on the Vertebrate Breed Ontology (`vbo.obo`, read
  2026-12-24): of 19,977 breed names, 15,336 hold a comma ("Broholmeren, Denmark (Dog)"), and none holds `;` or `|`. So the
  field does not use the shared `MULTI_SEP`, its description says so, and a test keeps a name with a comma whole.
- **Reverse writes `|`.** Order is kept as authored, blanks are dropped, an exact repeat is stated once.
- The warning is for a `breed` on a module whose species is human, stated or derived. An animal study with no breed draws
  no warning: absent means unstated.
- Strain stays out, as the entry says.

**Decided (the pm, 2026-12-25): `breed` does not narrow `duplicate_study_citation`**, nor the drafter's sameness test, as
built. It is context, as `ancestry` is, which was left out too; two breed lists may overlap (`Collie|Basenji` and `Collie`),
so "different" would not mean two claims. An estimate per breed is written with `stratum: breed` and `stratum_level`,
which already tells the rows apart; `breed`'s description says so.

**Built (2026-12-24, on a branch off 0.14, placed in 0.15 by D39).** `StudyRow.breed: list[str] | None`, `since
0.15.0`, split by its own declared rule (`spec._BREED_SEP`, `;` or `|`) in a `before` validator and tidied in an
`after` one (authored order, blanks dropped, exact repeats once, nothing left is `None`), so a list handed in directly
gets the same rule. Three touch points: the model, `_build_studies` (a `List(Utf8)` column, dropped through
`_omit_unstated_columns` when no row states one, beside `effect_direction`), and reverse (`STUDIES_CSV_FIELDS` and the
row dict, `|`-joined). `content_signature` follows `ancestry`: the authored list when stated, nothing when not. The
warning `breed_on_human_module` (`table_checks._check_breed_on_human_module`, pre-flight only, beside RM557's check)
fires when the stated `species` is 9606 or, with none stated, the build's taxon is; it names the basis, counts the rows
out of all study rows and names up to three. `compiler/tests/test_study_breed.py` holds both separators, a real comma
name kept whole, the tidy rule, the signature, the dog example with `German Shepherd Dog;Labrador Retriever` and
`Broholmeren, Denmark (Dog)|Collie` through compile → reverse → compile with equal `artifact.digest` and
`content_signature` in both modes, the absent column, and the warning on both human bases, both modes, plus its two
withholds. *Measured* with `.claude/compare-builds.py` against the `0.14` worktree: 26 of 26 reference examples, no move,
no file digest moved.

**Residuals** — at the 0.15 merge: INTEGRATION_0_15 § 1 lists `VALID_WARNING_CODES` / `breed_on_human_module` as an
old-reader break and the surface table names `StudyRow.breed`; until 0.15 opens, `test_first_seen` (whose uncut
release is still 0.14.0) and `test_old_reader_breaks` (comparing v0.13.0 against INTEGRATION_0_14) fail on this branch
by design. For the pm: `breed` does not narrow `duplicate_study_citation` or the drafting
sameness test (`table_checks._narrowing_cells`), so two rows of one paper on one variant that differ only in breed
warn as one claim written twice, and a drafter would not append the second. PROPOSAL_0_8_PT2 § 3 item 16 decided the
narrowing set "these three and no more" and left `ancestry` out, and the sizing above says nothing either way, so this
build does not add it. *Probed* on the dog example: two rows differing only in breed draw `duplicate_study_citation`
once, as a warning in both modes, never escalated under `--strict`; written with `stratum: breed` and
`stratum_level: Collie` / `Basenji` they draw nothing, so a breed-stratified estimate can say so today. Strain stays unfiled, as the entry says.

## RM688 — a structural-variant row cannot say how exact its extent is, and the format states no rule for when a sample's call is that row's variant

**Severity** medium · **Status** open — **a minor, decided: 0.15, designed** (the pm, 2026-12-24, D39) (S270, just-dna-lite's correspondence for its maintainer, through the embassy, 2026-12-24, read on 0.13.1) · **Owner** format (the allele grammar's semantics, a new optional table or columns), docs (SCHEMAS.md "The allele grammar") · *related* RM5, RM65, RM314, RM315, RM537, `@symbolic-alleles`, `@hosting-tri-state`, `@measure-tiling`, `@one-normalizer-two-spellings`, the three-valued algebra

**What happens.** A row can carry a symbolic allele with its length in the token (`<DEL:1500>`, RM5), and SCHEMAS.md
says how a sample's extent is read (`FORMAT/LEN` first, `INFO/END` only where it is absent, RM314). Nothing says when
a sample's structural call *is* the row's variant. A small variant matches by position and alleles; a deletion in a
person's file rarely has the start and length a paper states. So each consumer invents a rule, and one module gives
different answers in two apps. just-dna-lite matches nothing meanwhile; declined, it would match on exact type, start
and length, which reads almost every real call as absent.

**The three asks.** (1) An optional per-row statement of how exact the extent is: a breakpoint tolerance, or a
confidence interval on start and length, as papers give them. (2) A documented default rule for a row stating none.
(3) Whether a row may say that a larger call containing it also counts (a whole-gene deletion containing an exon
deletion): a decision about the evidence, so the author's.

**Checked here.** The rule the asker cites is just-vcf's `concordance` (`SvMatching`, its origin/main 94d2c32): truvari
bench's defaults, same first-level type, the two extents within `refdist` 500 bases, size similarity at least
`pctsize` 0.7, reciprocal overlap at least `pctovl` **0.0**, each side widened by its own `CIPOS`/`CIEND`. So the share
that gates it by default is size similarity, not overlap. Those defaults were set for callset against callset; a
paper's stated extent against one call is a different comparison, so they are a starting point, not a finding.

**Charter.** A tolerance describes the claim (how exactly the paper placed its breakpoints), never the sample, so it is
annotation (the data-agnostic north star); a default rule is stated semantics, as the binning tiling rules are (P1),
not code. Additive and optional (P3, P8). The SCHEMAS.md argument against an `SVLEN` column holds here too: a
tolerance is per ALT (`alts=<DEL:5>,<DUP:9>`), so a scalar column on the variant row cannot carry it.

Candidates:

1. **A per-allele extent table plus a stated default** (recommended): an optional `sv_extents.csv` keyed by
   `(variant_key, allele)`, one concern, carrying the paper's interval on start and on length and a three-valued
   `contained_counts`. SCHEMAS.md states the rule a consumer applies where the table says nothing: same first-level type,
   then extents agree within the row's interval if stated, else within the stated default, the sample's own `CIPOS`/
   `CIEND` widening its side. A sample call with no length is unknown, withheld, never absent. A larger call containing
   the row's extent counts when `contained_counts` is true, does not when false, and is reported as unknown when unset.
   Cost: a new authored table (full cost), and a default the format must defend.
2. **Columns on the variant row** (`pos_ci`, `len_ci`, `contained_counts`), allowed only with a single symbolic ALT.
   Cost: a row-level home that three of the allele columns lack (`genotype`, `HaplotypeRow.allele`,
   `VariantRow.effect_allele`, as SCHEMAS.md records for `SVLEN`), and a refusal for the multi-ALT case.
3. **The default rule only**, documented, no authored statement. Cost: a paper's precise breakpoints and its "a larger
   deletion counts" are lost, and the default must fit every paper.

**Open for sizing.** Which tables first (`variants.csv` alone, or `haplotypes.csv` too, for CYP2D6's `*5` deletion);
the default's numbers, and whether they are a constant or a module-level field; whether a copy-number row joins the same
rule once it is positional (RM65's implementation half). The asker's facts: their two public genomes' small-variant files
carry no symbolic alleles, only spelled-out indels (404 and 753 over 50 bases), and structural calls arrive in a
separate file per sample, read on their side.

**Sized (the pm, 2026-12-24): 0.15, candidate 1's direction** (first 0.14 by D4, moved the same evening by D39). **The build follows § 9 of
[PROPOSAL_0_14_PT2](proposals/PROPOSAL_0_14_PT2.md)** (the pm, the same day), which wins over this entry where they differ. § 9 settles:

- **The default's numbers, measured.** Truvari's defaults compare two callsets. The case here is a paper's stated extent
  against one sample's call, so the numbers were tried on published deletions beside called ones: truvari's accept 7 % of them, reciprocal
  overlap at 0.7 accepts 65 %.
- **Which tables first:** `variants.csv` alone. `haplotypes.csv` (CYP2D6 `*5`) and RM65's copy-number rows can join later under
  the same rule.
- **The unknown arm in full:** a call with no length, a type written differently, and a containing call where the row does
  not say whether it counts.

**Decided on the build (the pm, 2026-12-25, `build/014-rm688`):** two changes before it merges into 0.15 and three
choices accepted as built. The reasons are in [PROPOSAL_0_14_PT2 § 9](proposals/PROPOSAL_0_14_PT2.md), its addendum.

**Built (2026-12-24, on a branch off 0.14, `build/014-rm688`; placed in 0.15 by D39).** As § 9 designs it, for
`variants.csv` only. `just_dna_format.sv_extents` carries `SvExtentRow` (the new optional `sv_extents.csv`, keyed
`(rsid, chrom, start, allele)` through `keys`, registered in `_AUTHORED_NON_KIND_MODELS` and the compiler's
`AUTHORED_NON_KIND_TABLES`) and the rule as one pure function, `sv_call_verdict(start, allele, call, extent=None, *,
chrom=None) -> SvCallVerdict` (`matches: bool | None`, `reason` in the closed `SV_CALL_REASONS`), with
`sv_call_matches` (the answer alone) and `sv_any_call_matches` (Kleene "or" over several calls). The thresholds are named
constants (`SV_OVERLAP_MATCH` 0.7 and `SV_OVERLAP_UNKNOWN` 0.5, measured for deletions; `SV_INSERTION_START_DISTANCE`
500 and `SV_INSERTION_SIZE_SIMILARITY` 0.7, truvari's and unmeasured). The model refuses § 9's four refusals, so
`validate` and `compile` refuse alike; `compiler.sv_extent_checks` holds an rsID-named row's start range against the
described variant row and warns `sv_extent_describes_nothing` (a new warning code) for § 9's one warning, over the
resolved rows in both commands. `sv_extents.parquet` carries the authored cells verbatim plus the described row's
`variant_key`/`variant_chrom`/`variant_start`; reverse and the recompile reproduce both digests. The pm's § 9
addendum (2026-12-25) is applied: a covering call the row counts is a match at any overlap, 0.5 to 0.7 included, and
on a part no stated range replaces an answer only the call's `CIPOS`/`CIEND` reach is unknown (`widened_only`, a
new reason). With one stated range on a `DEL`/`DUP`/`INV` row, the other part is held to the overlap thresholds by
itself (the length as size similarity, the place as the overlap of two row-length intervals); against a stated range
the call's `CIPOS`/`CIEND` widen its side by taking the placement inside them closest to the row, and never an
insertion's length. One stated range widens only its own part (the pm's overrule of the builder's reading 2,
2026-12-25): the other part, an insertion's start distance and step 5's cover are read as written first, and met only
widened they answer unknown; a row stating both ranges keeps the widened reading for both parts. That the cover
follows the default, with one range or two, is the builder's reading, which the ruling's two parts do not name. The compiler also refuses two extent rows that describe one variant row's allele (one named by
rsID, one by position), which the key alone cannot see. **The open case, built 2026-12-25 on the pm's ruling (655002918):** an rsID-named row whose lone
`start` (stated without `chrom`) is no start of the variant its rsID names is refused under its own code,
`sv_extent_start_contradicts_variant`, since its remedy is the cell (correct or empty `start`), not the range or the
rsID; one that agrees stays valid, and an unplaced variant row holds nothing. **The lone `chrom`, built 2026-12-25 on the
pm's ruling (655038927):** a lone `chrom` naming no chromosome of that variant is refused under
`sv_extent_chrom_contradicts_variant`, with the same limits (any locus of a multi-locus rsID agrees, compared folded).
Docs: SCHEMAS.md § *When a sample's structural call is the row's allele*, TABLES.md, COMPILER.md, CONSUMING.md.

**Left at the build.** (1) `haplotypes.csv` (CYP2D6 `*5`) and RM65's copy-number rows are not described yet; § 9 lets them
join under the same key later, unfiled. (2) Duplications and inversions take the deletion thresholds unmeasured, and
the insertion thresholds are truvari's unmeasured; a measurement round for each is unfiled. (3) The seven deletions
§ 9 measured on are not in the repository, so the tests use ClinVar's 926 bp MSH2 deletion (rs1667266283) as the row
and calls placed around it, not those extents. (4) 0.15 has no upgrade note yet: the new table, the new public names
and the new closed member `sv_extent_describes_nothing` go into INTEGRATION_0_15 when it opens, and the field marks
say `0.15.0`, which this branch's `test_first_seen` (uncut 0.14.0) and `test_old_reader_breaks` (INTEGRATION_0_14)
do not yet know.

**Residuals** RM751 · RM752

## RM689 — a check skipped for a missing credential is recorded as `offline`, whose gloss says the run had no egress

**Severity** low · **Status** open — **a minor, decided: 0.15, candidate 1** (the pm, 2026-12-25, D39) (S271, just-module-creator's liaison, 2026-12-25, read on enricher 0.13.1 and trunk `a7bf83d8`) · **Owner** format (`VALID_VERIFICATION_SKIPS`, its gloss), enricher (`alphagenome_check.check_variant_impact`'s no-client branch), docs (ENRICHER.md) · *reopens* RM242's choice of member · *related* RM242, S48, `@unreachable-not-absent`, `@specific-rejection`, `@warning-code-names-the-finding`

**What happens.** `alphagenome check` run with egress and no `ALPHAGENOME_API_KEY` writes `skipped: "offline"` into
`verification.json`, the same record an `--offline` run writes; only `detail` tells the two apart. The member's gloss
in `vocab.py` is *the check needs egress and the run had none*, and the comment at the no-client branch repeats it. The
second run had egress and lacked a credential, so the record publishes a false statement about the publisher's run.

**Why RM242's reasoning does not settle it.** RM242 picked `offline` because a new member would make a consumer learn
a ninth spelling for what `detail` already says. Three things it did not weigh, all checked here:

1. **The vocabulary splits its members by what clears them.** Its own comment keeps `not_requested` and `offline`
   apart because only the second is "cleared by re-running with egress", and keeps `not_permitted` apart because a
   licence refusal is cleared by a declaration, and folding it into `offline` "would send a reader looking for a
   network problem that does not exist". A missing key is cleared by a credential, not by egress: by that rule it is a
   member of its own.
2. **The pass already tells them apart.** `check_variant_impact` records each unrefined variant in
   `result.unanswered` as `"offline"` on the `--offline` branch and `"no_client"` on this one; only the record
   collapses them.
3. **A host cannot filter on it.** Listing "checks that would run here with a key set" means parsing `detail`'s prose,
   the shape of the registry's S48 (a cap named only in prose).

**The class, measured.** Of the workspace's `skipped(…)` call sites, this branch is the only one a missing credential
reaches today: `NCBI_API_KEY` and `JUST_DNA_CONTACT_EMAIL` change rate limits, not whether a check runs, and the
PharmVar key serves drafting and its cache, not a verification record. So the item is the vocabulary's: whichever
member is chosen covers the next credentialed check too.

Candidates:

1. **A member for a missing credential** (`no_credential`; recommended, by the vocabulary's own clearing rule and the
   `not_permitted` precedent). The no-client branch writes it and `detail` keeps the sentence. Cost: a new closed
   member is an old-reader break, listed in the release's upgrade note § 1, so minor-class; and it reverses RM242's
   stated choice.
2. **Keep `offline` and fix its gloss** to *needs egress, or the credential it needs, and the run had neither*.
   Patch-scope text. Cost: the comment's "only the second is cleared by re-running with egress" must be rewritten too,
   or the block contradicts itself; and the typed field still cannot be filtered on the credential.
3. **Leave the gloss and say in ENRICHER.md that `offline` covers a missing credential.** Cost: the record and the
   vocabulary keep the false sentence; only a reader of the docs is told.

**Decided (the pm, 2026-12-25): candidate 1, `no_credential`, in 0.15.** The vocabulary already splits its members by
what clears them, so this follows its own rule, and `retired` was added the same way. It does not hold 0.14 (D39): the
record's `detail` states the true cause, and a new member stays legal in any later minor. The build writes the member
at the no-client branch, leaves `offline` and its gloss as they are, says in the vocabulary's comment that a credential
clears it, and lists it in the upgrade note's § 1 as an old-reader break. It reverses RM242's choice of member, and
RM242's entry in ROADMAP_HISTORY gets a pointer here when it ships.

**Meanwhile.** just-module-creator passes the record through verbatim and is not blocked.

**Built (2026-12-25, on the `0.15` branch).** `check_variant_impact` writes the new closed skip
`no_credential` when Atlas refinement has no client and `ALPHAGENOME_API_KEY` is unusable. The
detail sentence, per-variant `no_client` and explicit `--offline` path are unchanged. With a key set,
the same branch (extra missing, bindings missing, a failed connect, a caller's `None`) keeps
`offline`, as before: `no_credential` would be false there (the lead, at the landing).

**Residuals** RM711 (a member for each other no-client absence).

## RM690 — `net.stream_to_file` restarts a broken download from byte zero, so a host that cuts a large body mid-stream fails a bulk build every time

**Severity** medium · **Status** open — **a minor, decided: 0.15, by D39** (the pm, 2026-12-25) (S272, just-dna-registry's correspondence for its lead, 2026-12-25, read at 0.14 `d5f3526a`) · **Owner** enricher (`net.stream_to_file`, `gwas_catalog_build.download_gwas_catalog_file`) · *recurrence of* RM187 · *related* RM409, RM607, RM609, `@a-failed-fetch-is-not-a-no-op`, `@client-exception-contract`

**What happens.** `stream_to_file` retries a transport error up to `attempt_floor(3)` times, and every attempt opens a
plain GET with a fresh hasher and file: "Restarted from zero on each attempt" (its docstring; ENRICHER.md: "A retry
re-fetches from byte zero: there is no resume"). EBI's FTP host cuts large bodies mid-stream: this repository's own 014b
build log records `received 34423725 bytes, expected 98331404` on the `gwas_catalog` lane (by size,
`genomic-contexts.parquet`), recovered on a later attempt; the registry's build of the same lane failed all three. A
failed build keeps nothing (the `.part` is removed and the inputs sit in a `TemporaryDirectory`), and the give-up passes
no `remedy=`, so it does not name `--source`, the route that worked.

**RM187's two reasons for not resuming are now answered.** The host's range support is measured: RM607 read the release
folder's parquet footers by range, and RM609's `SummaryStatsClient._resumed` resumes a broken stream on the same host,
accepting only a 206 that starts at the byte it broke at. And the digest across two responses is one `hashlib` object
and one open file fed by both, in order; `If-Range` with the first response's `ETag` (else `Last-Modified`, both already
captured on `StreamedFile`) makes a changed file answer 200, which falls back to today's restart.

Candidates:

1. **`stream_to_file` resumes** (recommended): on a transport error after bytes arrived, the next attempt asks
   `Range: bytes=N-` with `If-Range`; a 206 starting at N continues the same hasher and file, anything else restarts from
   zero as today. Every bulk builder gains it at once. Plus **`remedy=` on the `gwas_catalog` download** naming
   `--source <release folder>`.
2. The `gwas_catalog` lane only, with RM609's measured attempt count for this host. Cost: every other `stream_to_file`
   lane keeps the policy that failed.
3. Keep fetched inputs across a failed build, so a re-run asks only for what is missing. Cost: a cache with its own
   invalidation, where a resume needs none; worth it only if (1) proves insufficient.

**Decided (the pm, 2026-12-25): candidate 1, both halves, in 0.15.** Candidate 3 is not built. The test cuts a real
local stream part-way and holds four answers: a 206 at the right byte resumes with the whole file's digest, a 206 at
another byte restarts, a 200 restarts, and a changed `ETag` restarts.

**Meanwhile.** The registry fetched the inputs with a resuming client and built with `--source`.

**Built (2026-12-25, on the `0.15` branch).** All bulk builders using `net.stream_to_file` can resume
a cut transfer with `Range` and `If-Range`. A matching 206 extends the staged file and SHA-256. A full
response or a rejected range starts the file and hash over. The GWAS Catalog error names
`--source <release folder>`. No inputs are cached across failed builds and the attempt floor is unchanged.

**Residuals** none.

## RM691 — the GWAS summary-statistics pass records why a study went unread as a sentence, against RM361, and nothing bounds a run in time

**Severity** medium · **Status** open — **a minor, decided: 0.15, by D39** (the pm, 2026-12-25) (S273, just-dna-registry's correspondence for its lead, 2026-12-25, read at 0.14 `d5f3526a`) · **Owner** enricher (`gwas_sumstats.enrich_gwas_summary_stats`, `SummaryStatsResult`, `SummaryStatsClient`), docs (ENRICHER.md's catch table, INTEGRATION_0_14.md) · *related* RM361, RM409, RM609, RM671, `@unreachable-not-absent`, `@client-exception-contract`, `@answered-is-not-absent`

**What happens, the cause.** RM361's rule (ENRICHER.md) is that a handler records a could-not-ask reason with
`net.could_not_ask_reason(exc)`: `retired` for a 410, `unreachable` for an outage, because an upgrade clears one and a
re-run the other. `SummaryStatsResult.unread: dict[str, str]` is filled with the exception's sentence at four arms
(`gwas_sumstats.py:1161`, `:1169`, `:1172`, `:1178`, checked at 0.14), though typed causes exist
(`SummaryStatsUnavailable`, `…Retired`, `…Mismatch`, `…StreamRefused`). The RM361 walk keys on arms that write the word
`unreachable`, so these pass it. `SummaryStatsUnavailable` never leaves the pass (every client call sits inside the study
loop's `except SummaryStatsError`), and the `strict` refusal is a plain `SummaryStatsError` whatever the causes, while
the catch table and INTEGRATION_0_14 tell a caller to catch it for "the source could not be reached". The
`SummaryStatsRetired` docstring ("raised out of the pass rather than recorded per study") contradicts RM609's built
behaviour.

**What happens, the time.** `SummaryStatsClient.timeout` is httpx's per-read wait, not a request's. Each request gets
eight attempts, a broken stream is reopened up to eight times with each reopen itself retried, and `max_stream_mb` caps
bytes, not time. Nothing bounds a run or stops it from outside; RM409 (`stream_to_file`'s `_stop`) and RM671
(`EuropePmcClient.supplement_seconds`, reported as `time limit`) are this tier's precedents, and RM671's own residual is
that its limit reached only the client field.

Candidates (recommended: all of 1 to 4, and 5 with 4):

1. **A cause per study**, additive: `unread_reasons: dict[str, str]` beside `unread`, `unreachable`/`retired` from
   `could_not_ask_reason` and closed members for the rest (`mismatch`, `too_large`, `not_published`, `time_limit`); the
   RM361 walk widened to the arms that write `str(exc)`. Alternative shape: `LiteratureResult.unread_supplements`'s
   `dict[accession, dict[reason, str]]`.
2. Under `strict`, raise `SummaryStatsUnavailable` when every unread study was could-not-ask, so the catch table is true.
3. The `SummaryStatsRetired` docstring corrected.
4. **A deadline per run (and per study)** reachable from `enrich_gwas_summary_stats` and the command, not only the
   client: a study that runs out is `unread` with `time_limit`, studies already read are kept.
5. A `threading.Event` stop, as RM409, checked between requests and chunks.

**Decided (the pm, 2026-12-25): 1 to 5, in 0.15**, candidate 1 in its first shape (`unread_reasons: dict[str, str]`
beside `unread`): a study has one reason, and `unread` stays as it is. Under 2, a mix of causes keeps the plain
`SummaryStatsError`. **One line is 0.14's:** ENRICHER.md and INTEGRATION_0_14 name `SummaryStatsUnavailable` as something
to catch around `enrich_gwas_summary_stats`, and it never leaves the pass there. 0.14's text says so (the causes are in
`unread`, a `strict` refusal is a plain `SummaryStatsError`), and 0.15 changes the behaviour. It does not hold 0.14 beyond that text.

**Meanwhile.** The registry quotes the sentence and caps studies, lookups and streamed MB as a stand-in for time.

**Built (2026-12-25, on the `0.15` branch).** `unread_reasons` pairs each sentence with a closed reason,
and the RM361 walk checks handlers that write the sentence. Strict refusals due solely to outages and
retirements raise `SummaryStatsUnavailable`. The pass and command bound reads per study and per run,
including retries and resumed streams. A Python caller can stop reads with an event. The limits are
cooperative and leave completed studies available in best effort. No reason is written to the module.

**Residuals** RM713 (the command's study lists, uncapped). The RM609 exemption comment and the upgrade
note's RM690 and RM699 lines were done by the lead at the landing.

## RM692 — `KEY_COMPARES` declares nothing for `gwas_catalog`, so the declaration answers exact while the lane's readers fold in hand-written SQL

**Severity** low · **Status** open — **a minor, decided: 0.15, by D39** (the pm, 2026-12-25) (S274, just-dna-registry's correspondence for its lead, 2026-12-25, read at 0.14 `d5f3526a`) · **Owner** enricher (`key_compare.KEY_COMPARES`, `gwas_catalog`'s four readers) · *related* RM454, RM608, RM647, `@anything-keyed-is-normalized`, `@registry-completeness`

**What happens.** `KEY_COMPARES` has no `gwas_catalog` entry (checked at 0.14), so `lane_compare("gwas_catalog", …)`
answers `EXACT` for every column. The lane's readers, which RM608's drafter reads through, compare in their own SQL:
`read_gene_contexts` by `lower(trim(gene))` against a `gene_key` probe (the ASCII-only pairing RM454 replaced elsewhere
with the derived Unicode fold), `read_rsid_contexts` and `read_association_links` through `key_rsid` against columns
the builder lower-cases, and `read_trait_association_links` by `upper(replace(efo_id, ':', '_'))`. `key_compare.py`'s
own header says each keyed function builds its SQL from its entry "so the two routes cannot compare apart", and RM454's
changelog says every keyed snapshot compare is declared. A host reading the declaration with `hfe` finds nothing where
the reader finds rows, and an empty answer reads as "no context for this gene". The guard iterates declared entries
only, so a lane with none passes; RM647 declared `dbsnp_history` though it is local-only, so local is no exemption.
(`gtex_eqtl` has no entry either; its keys are Ensembl ids, where exact may be right, and the guard below makes that a
statement.)

Candidates (recommended: both):

1. **Declare the lane**: `associations` (`linked_rsid` as an rsID), `genomic-contexts` (`gene` by `gene_key`, `rs_id` as
   an rsID) and the trait compare, and build the four queries from those entries, as RM454 did for the others.
2. **A completeness guard**: every module with a keyed lane reader either has an entry or is named as compared exactly
   (`gtex_eqtl`'s Ensembl ids, if so judged), an equality over the walked set.

**Decided (the pm, 2026-12-25): both, in 0.15.** `gtex_eqtl` is named as compared exactly, with its reason (Ensembl ids),
once the build has read its readers and found no fold there.

**Meanwhile.** The registry compares this lane's rsIDs with its own rsID compare; gene keys compare exactly, as declared.

**Built (2026-12-25, on the `0.15` branch).** The two GWAS Catalog context readers and two link
readers take their predicates and probes from `KEY_COMPARES`, including the Unicode gene fold and
each trait record's ontology ID. A walk of keyed parquet readers checks the declarations and names
the exact AVI join. GTEx strips gene versions and folds case, so its column comparisons are declared
too. The GTEx reader and the separate per-rsID GWAS mapping were outside the four readers changed.

**Residuals** RM718 (`read_associations` and `lookup_eqtl` still compare in hand-written SQL beside their
entries, filed on `main`).

## RM693 — a spec table that is not UTF-8 escapes the shared table readers and the drafters as a bare `UnicodeDecodeError`

**Severity** low · **Status** open — **a minor, decided: 0.15, by D39** (the pm, 2026-12-25) (S275, just-dna-registry's correspondence for its lead, 2026-12-25, read at 0.14 `d5f3526a`) · **Owner** compiler (`load.load_csv_rows`, the module-spec loader, `draft.append_partial_rows`), enricher (`gwas_draft._module_rsids`, `drafting._projected_rows`), docs (COMPILER.md's error-code table, ENRICHER.md's catch table) · *related* RM378, `@specific-rejection`, `@client-exception-contract`

**What happens.** `gwas_draft._module_rsids` opens `variants.csv` as UTF-8 and iterates it with no `except` (checked at
0.14), before the dry-run branch, so a byte that is not UTF-8 raises `UnicodeDecodeError` out of `draft_from_gwas`;
`draft-gwas` catches `(GwasDraftError, DraftError)` only. The shared readers have the same gap: `load_csv_rows` (whose
other refusals are `CodedError`s since RM378), the module-spec loader (catches `yaml.YAMLError` only),
`append_partial_rows`, and `drafting._projected_rows`, reached by the ClinVar, ClinPGx, CPIC and PubMind drafters. The
tier already answers it elsewhere: `require_species` turns an undecodable `module_spec.yaml` into
`SpeciesDeclarationError`, the manifest checks report `not_utf8` with the first bad byte's offset, and `mane_build`
translates the error. The input was made up by the reporter; the raise sites are read from the code.

Candidates:

1. **At the readers** (recommended): `load_csv_rows` and the spec loader refuse with a `CodedError` under a code
   COMPILER.md names (a new `table_not_utf8`, or `not_utf8` if one code should cover both tiers), naming the file and the
   first bad byte's offset; each raw-`open` reader raises its caller's own error type with the same sentence.
2. `draft_from_gwas` alone raises `GwasDraftError` from `_module_rsids`, the rest later. Cost: four other entry points
   keep the bare builtin.

**Decided (the pm, 2026-12-25): candidate 1, in 0.15, under one code, `not_utf8`**, for the tables and
`module_spec.yaml` alike. The remedy is one (save the file as UTF-8), so it is one code, and the manifest checks already
use that word. A `csv.Error` at the same readers gets the same treatment in the same change if the build can produce one
from a real file; it needs its own code, since its remedy is another.

**Meanwhile.** The registry catches `UnicodeDecodeError` and `csv.Error` around every drafter and answers 422.

**Built (2026-12-25, on the `0.15` branch).** The shared loaders report `not_utf8` with the filename
and absolute byte offset. A field beyond the CSV parser's limit reproduced `csv.Error`, now reported
as `csv_malformed`. The draft appenders, GWAS rsID reader and draft projections use the same messages
through their callers' error types. Validation skips a second raw read of an unreadable variants table.
The CSV dialect and field limit stay unchanged. The registry's own handlers are outside this build.

**Residuals**: none. The two integration-note rows the build named, for RM696 and RM703, were
already on the `0.15` branch (8c39112f).








## RM695 — the summary-statistics matcher accepts a study line in either allele order for an indel, so one line answers for a deletion and for its mirrored insertion

**Severity** medium · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (L1: the 0.14 review round, 2026-12-25, the lanes report's Class 1, read at `3553ff68`) · **Owner** enricher (`gwas_sumstats._spellings`, `gwas_sumstats._match`) · *related* RM449, RM609, `@hosting-tri-state`

**What happens.** `_spellings` builds both orientations of every study line, `{trim(p, first, second), trim(p,
second, first)}`, whatever the alleles' lengths (`gwas_sumstats.py:969-975` at `3553ff68`), and `_match` accepts any
member of that set (`:1250-1252`). `trim_allele` keeps the anchor, so a deletion `(p, CA, C)` and the mirrored
insertion `(p, C, CA)` both match the same line. This is RM449's class (`@hosting-tri-state`: a mirrored insertion and
deletion at one position read one genotype as opposite events). The GTEx reader in the same release refuses exactly
this swap (`gtex_eqtl.py`, `swap = len(query_ref) == len(query_alt)`), and 0.14's upgrade note says of it "a swapped
indel does not: it is the mirrored event". The summary-statistics matcher has no such condition.

**Evidence** (the 0.14 review round, 2026-12-25, the lanes reviewer, run on the test suite's doubles and the real lanes):

- A module holding a deletion and its mirror at 1:1000, against a study whose one line is `{effect CA, other C}`: both
  variants come back `found`, each with that same row (`effect CA other C beta 0.5`). One line cannot be both events,
  so at least one row is a false claim, whatever the file's allele order.
- End to end through `enrich_gwas_summary_stats`, with the real GCST90448601 record: `apoe_epsilon`'s rs7412 resolved
  as the deletion 19:44908822 CG>C, against a file holding only the insertion line `effect=CG other=C` (`variant_id
  19_44908822_C_CG`). The output is `found ['GCST90448601:rs7412']` with `effect CG other C beta 0.25`, and no warning.
  The answer should have been `other_alleles`.
- Frequency: GTEx v8's MAF ≥ 1% list holds 762,535 indels among 10,770,860 variants, and no anchor carries both `a>b`
  and `b>a` with unequal lengths. Common mirrored pairs essentially do not occur. A rare module event against a common
  mirror was not measured.

**The order the files use.** Every fixture line orders the pair as REF, then the effect allele: GWAS-SSF's
`variant_id` equals `chr_pos_<other>_<effect>` on both of its lines, and the legacy layout's `hm_variant_id` equals
`chr_pos_<hm_other>_<hm_effect>` on all 10 placed lines. All of those lines are SNVs, so other = REF is established for
SNVs and only inferred for indels.

**Why it matters.** It is a wrong answer with no warning: a module's deletion takes the effect size a study published
for the insertion. The reviewer recommended the repair before the 0.14 cut, as one condition that moves no public
surface; the pm placed it in 0.15, since no real instance was found. PROPOSAL_0_14_PT2 §3 chose "the unordered allele
pair" without addressing indels, and neither FAQ.md, ROADMAP_HISTORY nor ENRICHER.md records a reason that refuses the
repair.


1. **Accept the swapped orientation only when the two alleles have equal length** (recommended, the pm's wording), as
   the GTEx reader does, so an indel matches only as `(other, effect) == (ref, alt)`. A test with an insertion line
   against a deletion locus.
2. If the inferred indel order is not to be relied on: withhold an indel match whose order is not established, and
   count it with `other_alleles`. Neither candidate moves a name, a column or a code.

**Decided (the pm, 2026-12-25):** candidate 1.

**Built (2026-12-25, on the `0.15` branch).** The matcher trims the study's other and effect alleles
as REF and ALT and tries the reverse order only for equal lengths. A test puts both events at one
position and checks that only the matching event receives the study's beta, in both directions.
The mirror gets `other_alleles`. The pass keeps existing rows and adds no column, code or public name.

**Residuals**: none. The module docstring the build named, which still called every pair unordered,
was corrected by the lead in the same landing.

## RM696 — `species_from_fields` raises on a compiler stamp it cannot order, the compiler's own fallback stamp among them, where it has an `unknown` arm to withhold with

**Severity** medium · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (F3: the 0.14 review round, 2026-12-25, the format report's Class 3, read at `3553ff68`) · **Owner** format (`manifest.species_from_fields`, `manifest.compiler_release`) · *related* RM652, D31, `@an-absent-input-is-the-unknown-arm-and-a-malformed-one-is-the-refusal`

**What happens.** `species_from_fields` (`manifest.py:2480` at `3553ff68`) calls `compiler_release` (`:2452`) to tell
a pre-0.14 artifact from a later one, and `compiler_release` raises `ValueError` on any stamp that is not
`MAJOR.MINOR.PATCH` with an optional pre-release. The function already has an `unknown` arm, and raising is not
withholding. Three stamps it raises on:

- `just-dna-compiler unknown`, the compiler's **own** fallback stamp when its package metadata is absent
  (`compiler/.../manifest.py:112-116`);
- `just-dna-compiler 0.14.0.post1` and `just-dna-compiler 0.14.0+g1234`, both legal PEP 440 versions.

**Evidence** (the 0.14 review round, 2026-12-25, the format reviewer, run):
`species_from_fields(species=None, genome_build='GRCh38', compiler_version='just-dna-compiler unknown')` raises `a
compiler version stamp must end in MAJOR.MINOR.PATCH …`, and so do the `.post1` and `+g1234` stamps. Not seen in the
wild: `module_species` raised on none of the six real manifests on the reviewer's machine (stamps 0.3.0 to 0.7.1), and
the repository holds no compiled `manifest.json`.

**Why it matters.** A host that compiles from an uninstalled tree stamps `unknown`, and every species read of that
artifact then raises instead of answering. The reviewer rates that a B1 for such a host, and not proven in the wild.
`@an-absent-input-is-the-unknown-arm-and-a-malformed-one-is-the-refusal` is the rule to read before the repair:
`release_version` refuses a malformed stamp on purpose, and that refusal stays. The question here is the species
reader, for which the compiler's own `unknown` stamp says the release is not known.


1. **In `species_from_fields`, read a stamp that cannot be ordered as "not known to be pre-0.14"** (recommended, the
   reviewer's) and fall through to the `genome_build` and `unknown` arms. `release_version`'s refusal is untouched, and
   no surface changes.

**Decided (the pm, 2026-12-25):** candidate 1.

**Built (2026-12-25, on the `0.15` branch).** `species_from_fields` skips the legacy human default
when it cannot order a nonblank compiler stamp. With no stated species it reads the assembly's
taxon or returns `unknown`. The manifest and registry card use the same rule. Absent and blank
stamps keep the legacy default. The stamp grammar and `release_version` refusal are unchanged.

**Residuals** none.

## RM697 — `species_name` adds a second, misleading error ("requires species") when `species` was given and failed its own validation

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (F4: the 0.14 review round, 2026-12-25, the format report's Class 4, read at `3553ff68`) · **Owner** format (`manifest._species_name`, on `ModuleManifest` and `ModuleSpecConfig`) · *related* RM652, `@specific-rejection`

**What happens.** The `species_name` validator (`manifest.py:2129` at `3553ff68`) reads `info.data["species"]`. When
`species` failed its own validation, it is absent from `info.data`, and the label then reports that it requires a
species as well, though one was given.

**Evidence** (the 0.14 review round, 2026-12-25, the format reviewer, run):
`ModuleManifest.model_validate({..., 'species': '9615', 'species_name': 'Canis familiaris'})` under `strict=True`
gives two errors: `('species',) Input should be a valid integer` and `('species_name',) species_name requires
species`. `ModuleSpecConfig` does the same.

**Why it matters.** The verdict is right and the second sentence is wrong: it sends an author looking for a missing
line that is there.


1. **Skip the label check when `species` is absent from `info.data` but the input carried a value** (recommended, the
   reviewer's). Moves no surface.

**Decided (the pm, 2026-12-25):** candidate 1.

**Built (2026-12-25, on the `0.15` branch).** The shared `_species_name` validator skips the
label check when `species` failed validation. Both models still refuse a label with an omitted
or null id and check the label's spelling and agreement with a valid id. No field, default
or accepted input changed.

**Residuals** none.

## RM698 — two 0.14 manifest additions, `ModuleManifest.gwas_summary_stats` and the fields of `GwasSummaryStats`, carry no `since` marker where their siblings do

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (F5: the 0.14 review round, 2026-12-25, the format report's Class 5, read at `3553ff68`) · **Owner** format (`manifest.ModuleManifest`, `manifest.GwasSummaryStats`) · *related* RM609, `@a-generic-refusal-cannot-name-its-own-cause`, `@registry-completeness`

**What happens.** `ModuleManifest.gwas_summary_stats` (`manifest.py:2287` at `3553ff68`) and the fields of
`GwasSummaryStats` (`manifest.py:1009`) were added in 0.14 and carry no `since("0.14.0")`. The other 0.14 manifest
additions do: `species`, `species_name`, the `diplotype_*` fields and `missing_ref_count`.

**Evidence** (the 0.14 review round, 2026-12-25, the format reviewer, read). `test_first_seen` passed (58 passed),
because it walks the authored models only, so nothing measures the manifest's markers.

**Why it matters.** Cosmetic today. A reader of the manifest model cannot tell from the field when it first appeared,
where every sibling says so.


1. **Add the markers** (recommended, the reviewer's). Moves nothing.

**Decided (the pm, 2026-12-25):** candidate 1.

**Built (2026-12-25, on the `0.15` branch).** Added `since("0.14.0")` to
`ModuleManifest.gwas_summary_stats` and every field of `GwasSummaryStats`. Tests read both
levels through `field_first_seen`. The block remains optional, its fields remain required
and the compiler writes the same manifest.

**Residuals** none.

## RM699 — the species placement pass counts a recorded `resolution.csv` row as covered or placed whatever its build, so a GRCh38 row left from before the species was stated keeps the module's own species from ever being asked

**Severity** medium · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (S2: the 0.14 review round, 2026-12-25, the species report's C2, read at `3553ff68`) · **Owner** enricher (`species_placement`, `enrich/orchestration.py`'s decline path) · *related* RM683, RM684, `@restamp-for-build`, `@build-in-manifest-only`

**What happens.** The species pass decides what it still has to ask from the rows already recorded, keyed on
`variant_key` alone: `covered = set(existing)` (`species_placement.py:153-163` at `3553ff68`), and `placed` reads any
row's chrom and start (`:95-100`). The decline path's `unresolved_keys` does the same (`orchestration.py:1072-1080`).
No row's `genome_build` is compared with the module's. The human path's carry-forward is equally build-blind, and that
predates 0.14.

**Evidence** (the 0.14 review round, 2026-12-25, the species reviewer). Run: a module stating dog on `ROS_Cfam_1.0`,
rsID-only, plus a hand-written `GRCh38` row at `5:1000000`. Offline `enrich` gives `rows: 1 unresolved: []
fully_resolved: True species_link: None`: the dog was never asked, and online it would not be either. Read, not run,
the ordinary path: a run made before the author stated the species can leave a GRCh38 `not_found` row, which stays in
`covered`, so the species pass never asks Ensembl's dog for that rsID unless `--rederive` is given.

**Why it matters.** A module reads as fully resolved on its own species while every placement it holds is another
assembly's, and nothing says so.


1. **Count a recorded row as covered or placed only when `row.genome_build` equals the module's build** (recommended,
   the reviewer's), on the species path and the decline path. No public surface changes. Whether the human path's
   carry-forward takes the same condition is for the build to decide; it predates 0.14.

**Decided (the pm, 2026-12-25):** candidate 1, on the species path and the decline path. The human path keeps its carry-forward: off GRCh38 it asks nothing, so there is no re-ask to win.

**Built (2026-12-25, on the `0.15` branch).** Only a recorded answer on the module's build covers an rsID
on the species pass. Both that pass and a plain decline require a position on the same build to count
a recorded row as a placement. An unanswered lookup preserves the old rows. Targeted re-derivation
leaves unselected gaps unresolved. The human path and public surface are unchanged.

**Residuals** none.

## RM700 — RM683's sized reference-base check was built for indels only, so a species placement of a substitution is written without its reference base read

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (S3: the 0.14 review round, 2026-12-25, the species report's C3, read at `3553ff68`) · **Owner** enricher (`ensembl_species`), docs (RM683's record) · *related* RM683, `@ref-mismatch-causes`

**What happens.** RM683's sizing reads: "the reference base is checked against `sequence/region/<species>`. A mismatch
writes no row." The build reads a base only to anchor an indel: `_base` is reached only on the `"-" in sides` branch
(`ensembl_species.py:366-381` at `3553ff68`). RM683's "Built" text and ENRICHER.md describe only the indel anchor read,
so the docs are honest about what was built; the departure from the sizing has no addendum.

**Evidence** (the 0.14 review round, 2026-12-25, the species reviewer, run on the test double): an FGF5 mapping served
as `A/T` where the base double answers `G` is placed as `('32', 4533621, 'A', 'T', 'resolved')`. The requests made are
`/info/assembly`, `/info/data` and `/variation/…/rs851828354`, with no `/sequence/` request.

**Why it matters.** No real wrong row is shown: Ensembl's own `allele_string` is the assembly's reference by
construction. What is missing is the check the sizing promised, and the record that it was dropped.

Candidates (the reviewer ranks neither; the first is what RM683 was sized to do):

1. **Read one base per substitution placement and withhold the row on a mismatch.** No surface change.
2. Record the dropped check as an addendum to RM683, with the reason (`allele_string` is the reference by construction).

**Decided (the pm, 2026-12-25):** candidate 1. RM683 was sized with this check, and a placement no one compared to the reference is the kind of error a reader cannot see.

**Built (2026-12-25, on the `0.15` branch).** The species client now checks each single-base substitution
against Ensembl's sequence for the module's assembly. It reads once per trimmed locus, even with several
ALTs. A mismatch or an unreadable base withholds that locus without turning the rsID into an absence.
The indel anchor read, the human resolver and the rules for carrying recorded rows forward are unchanged.

**Residuals** none.

## RM701 — the species placement pass carries every recorded row forward, so a row for a subject no longer authored is never pruned

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (S4: the 0.14 review round, 2026-12-25, the species report's C4, read at `3553ff68`) · **Owner** enricher (`species_placement`) · *related* RM683, `@rederive-never-shortens`

**What happens.** `carried` keeps every recorded row this run did not answer (`species_placement.py:353` at
`3553ff68`), including rows for subjects the module no longer authors. The human path sorts those out with
`_leftovers`; the species path does not.

**Evidence** (the 0.14 review round, 2026-12-25, the species reviewer): read, not run.

**Why it matters.** `resolution.csv` on a non-human module keeps placements for variants the author deleted, and they
travel with the module.


1. **Route the species pass's carry-forward through `_leftovers`** (recommended, the reviewer's), as the human path does.

**Decided (the pm, 2026-12-25):** candidate 1.

**Built (2026-12-25, on the `0.15` branch).** The species pass carries unanswered rows only for
current subjects. At the write, `_leftovers` reports deleted variants and obsolete keys, keeping
only deleted variants' manual rows in the file and out of the result. This applies to ordinary,
full and targeted runs. A decline or a run with no rsID to ask about still writes nothing.

**Residuals** none.

## RM702 — `catalog_terms.prepare_catalog_terms` is a public human-only function taking a spec directory with no species gate, and the registry walk cannot see it

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (S5: the 0.14 review round, 2026-12-25, the species report's C5, read at `3553ff68`) · **Owner** enricher (`catalog_terms.prepare_catalog_terms`, `pass_species.PASS_SPECIES`) · *related* RM551, RM667, RM685, `@registry-completeness`

**What happens.** `prepare_catalog_terms(spec, build, …)` is public (0.14's upgrade note names it in RM551's row), asks
the PGS Catalog, and has no `require_species`. `test_every_cli_pass_declares_species` (`test_pass_species.py:565` at
`3553ff68`) walks only the functions reached from CLI commands, and this one is reached only through `enrich`, so the
walk does not see it: it is not exempted with a reason, it is missing.

**Evidence** (the 0.14 review round, 2026-12-25, the species reviewer, read). Its only caller is safe: since RM685
`enrich` calls it after the species decline (`orchestration.py:1092`). A host calling it directly on a dog module
would ask the Catalog.

**Why it matters.** RM667's rule is that no pass writes human facts into another species' module, and a library
caller can reach this one around the gate.


1. **Give it `require_species` and an entry in `PASS_SPECIES`** (recommended, the reviewer's).

**Decided (the pm, 2026-12-25):** candidate 1. It is a new refusal on a public function, listed under Behaviour changes.

**Built (2026-12-25, on the `0.15` branch).** `prepare_catalog_terms` now calls `require_species`
before looking for a sidecar. Its `PASS_SPECIES` entry names the PGS Catalog and covers humans only.
The registry test follows `enrich` into its locked run to find public passes taking a spec and a client.
A direct call on the dog example with a bound score refuses before either host sees a request.
The function signature and the earlier decline in `enrich` are unchanged.

**Residuals** RM715 (`model_frequencies` has no species gate, filed on `main`). The upgrade note's
Behaviour changes row for the direct refusal is written (8c39112f).

## RM703 — the ClinPGx cited-deletion level fallback accepts any genotype spelling, so a genotype ClinPGx never published no longer raises the unmatched warning

**Severity** medium · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (D1: the 0.14 review round, 2026-12-25, the drafting report's C1, read at `3553ff68`) · **Owner** enricher (`clinpgx.enrich_clinpgx`, the cited-deletion fallback) · *related* RM533, RM673, RM674, `@clinpgx-per-genotype`

**What happens.** RM533 lets a row citing a ClinPGx annotation that holds a `del` genotype match on the annotation's
evidence level when its genotype has no direct match. The level it compares is right, since ClinPGx's evidence level
belongs to the annotation. But the fallback block runs for any such row whatever its genotype
(`clinpgx.py:574` at `3553ff68`), so the 0.13 warning that the authored genotype matches nothing ClinPGx holds is lost.
It reaches only rows citing one of the deletion annotations: 42 rsIDs in `clinpgx_2026-08-05`.

**Evidence** (the 0.14 review round, 2026-12-25, the drafting reviewer, run offline). A row citing annotation
1447964142 (F508del, cysteamine) with the correct level, through `enrich_clinpgx(mode="strict", offline=True)`:
`A/ATCT` and `G/G` both give `unmatched: [] warnings: []`. `G/G` is no genotype at that site, yet it passes `strict`
silently. The same probe against the 0.13 sources gives, for both genotypes, `unmatched: ['rs113993960 + cysteamine']`
and `1 authored annotation(s) have no matching ClinPGx record: …`. So for `G/G` this is a regression; for `A/ATCT` it is
RM533's intended change.

**Why it matters.** A narrowing of a check that `strict` relied on: a genotype ClinPGx never published is now accepted
silently on these rsIDs.


1. **Take the fallback only for a genotype the deletion could produce in the drafter's frame** (recommended, the
   reviewer's): take the stated deleted bases `B` from the annotation's own siblings and accept alleles of the form
   `{x, x+rot(B)}` with one anchor `x`. The homozygous single-base form stays accepted, since its anchor is unknown
   without Ensembl. Anything else goes back to `unmatched`. Internal only.

**Decided (the pm, 2026-12-25):** candidate 1.

**Built (2026-12-25, on the `0.15` branch).** After a direct miss, the cited deletion's level applies
only to a pair sharing one anchor and differing by a rotation of the bases stated under that id,
or to two copies of a single base. Other calls go straight to the existing unmatched warning.
There is no Ensembl lookup, so the review's `G/G` remains eligible under the decided exception.
Direct genotype matching and the public surface are unchanged.

**Residuals** RM712 (the direct match compares sorted characters, so `CTC/TTT` matches `CTT/CTT`).

## RM704 — `draft-gwas --include-flank` writes the nearest gene into `variants.csv`'s `gene` cell with nothing in the row marking it as between genes

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (D2: the 0.14 review round, 2026-12-25, the drafting report's C2, read at `3553ff68`) · **Owner** enricher (`gwas_draft`, `draft-gwas --include-flank`) · *related* RM608, `@gene-locus-relationship`

**What happens.** With `--include-flank`, the drafter sets `spelling[rsid] = symbol` for a link that is `intergenic is
True and closest is True` (`gwas_draft.py:296-298` at `3553ff68`), so an intergenic variant gets the nearest gene in
`variants.csv`'s `gene`. The flank reading is opt-in, and it is named in the run's notes and in
`GwasDraftResult.drawn`, but the cell persists and the note does not. A later reader sees `gene=APOE` on an intergenic
variant, the same cell a variant inside the gene carries.

**Evidence** (the 0.14 review round, 2026-12-25, the drafting reviewer): read, not run against a real lane; the logic is
plain at the lines above.

**Why it matters.** The module states a gene–variant relationship the source did not: the Catalog said "nearest",
the cell says "in".

Candidates (neither moves a public surface):

1. **Leave `gene` empty for flank stubs** (recommended, listed first by the reviewer), as trait stubs outside a single
   gene already do (`no_single_gene`).
2. Record the reading in the licence or draft provenance row.

**Decided (the pm, 2026-12-25):** candidate 1. The run's notes still name the nearest gene.

**Built (2026-12-25, on the `0.15` branch).** `draft-gwas --include-flank` leaves `gene` empty
on new flank stubs. The notes name the closest gene, `drawn` keeps the flank reading and the
effects pass still receives the rsID. Inside hits keep the lane's gene spelling. The drafter
leaves existing rows alone and adds no provenance field.

The build named one gap, fixed by the lead in the same landing: the `without_association` note said
a flank hit lies inside the queried gene when no single-variant association survived the filters; it
now counts the flank hits apart (`GwasDraftResult.without_association_flank`) and says they have the
gene as their closest gene.

**Residuals**: none.

## RM705 — the 0.14 review round's smaller lane and asset notes: a GTEx build from `--source` keeps `MM/DD/YY`, the publisher sends a `license_sha256` without its file, merged rsIDs offline are unmeasured, and the GWAS Catalog slice has no README

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (the 0.14 review round, 2026-12-25: the lanes report's smaller items 1 to 3, the drafting report's hygiene notes, read at `3553ff68`) · **Owner** enricher (`gtex_eqtl_build`, the snapshot publisher, `resolve_gwas_catalog_reference`, the `gwas_catalog` lane reader), assets (`assets/gwas_catalog_slice/`) · *related* RM607, `@a-publish-may-not-orphan-the-bytes-it-stops-describing`, `@rsid-not-per-allele`, `@ncbi-merge-oracle`

Four notes, each small, filed together as the pm placed them. The lanes report's fourth smaller item (the
`gwas_catalog` repository's name) is fixed in 0.14 and is not here.

1. **A GTEx build from `--source` leaves the dated acknowledgement as the literal `MM/DD/YY`** (read, not run: it needs
   the 1.6 GB inputs). `gtex_eqtl_build.py` fills the date only under `if source is None:`. A snapshot built from local
   inputs and then published would carry an unfilled acknowledgement. **Repair:** fill it from the build date, or refuse
   to publish a placeholder.
2. **The publisher does not require the licence file a `release.json` pins** (read). `resolve_gtex_eqtl_reference`
   requires `LICENSE.txt`, `resolve_gwas_catalog_reference` does not, and the publish plan adds `LICENSE.txt` only "if
   readable". A `gwas_catalog` snapshot that lost its `LICENSE.txt` would still publish, with a `license_sha256` pinning
   a file nobody receives. Not a normal run. **Repair:** the publisher refuses when `license_sha256` is set and the file
   is absent.
3. **Offline `not_found` is not measured for merged rsIDs** (unproven: it needs the network). The lane keys on
   `_links.snp` literally, and GWAS_CATALOG_BULK §3 says the offline/online equality "covers neither case" of a merged
   rsID. **Repair:** probe the REST API on one merged rsID; if REST matches it, the offline reader looks up
   `rsid_current` from `resolution.csv` too.
4. **`assets/gwas_catalog_slice/` (added in 0.14 by RM607) has no README.** Every sibling slice states its provenance,
   release and terms. The GWAS Catalog places no restriction (`licensing.GWAS_CATALOG_TERMS`), so this is no licence
   breach, only a missing provenance record. **Repair:** a README in the siblings' shape.

The drafting report also notes that the FGF5 dog example's coordinate and rsID (`rs851828354` at `ROS_Cfam_1.0`
32:4533621 G>T) were not verified, since the brief barred fetching and no workspace source answers for a dog rsID (the
example's README says so). Its internal claims agree with each other. That is recorded here so it is not lost; it owes
a check once a source that answers for a non-human rsID is in reach, which is RM15's ground.

**Decided (the pm, 2026-12-25):** all four, with a fifth: `cache rebuild --source gwas_catalog=<folder>` refuses the release folder that the lane's own builder takes (*seen* 2026-12-25), so the option accepts a folder for a lane whose source is one. Item 1 fills the date; item 2 refuses.

**Built (2026-12-25, on the `0.15` branch).** Local GTEx builds date the acknowledgement from
`built_at` before pinning it. Snapshot planning, rehearsal and publication refuse a missing
`LICENSE.txt` when `release.json` pins it. The GWAS Catalog slice has a provenance README.
An opt-in REST test compares rs77121243 with its successor rs334; the lead ran it live on
2026-12-25 and it passed: REST answers the old id only with associations that link it literally,
never rs334's, so the offline reader's literal `_links.snp` rule already agrees with REST and no
`rsid_current` lookup is added. The fifth part, built by the lead: `cache rebuild --source` takes a
folder for a lane whose builder reads one (`CacheLane.source_is_folder`, set for `gwas_catalog` and
`gtex_eqtl`; the GWAS Catalog lane still takes its ancestry file too), and a one-file lane still
refuses a folder before the run. The FGF5 check remains with RM15, as the entry records.

**Residuals**: none.

## RM706 — whether a gene-symbol pass should refuse a module whose `genome_build` is a non-human assembly but which states no species, since the species gate reads only a stated taxon

**Severity** medium · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round: "Whether a pass should refuse on the build alone is a 0.15 item, since it changes D31's reading of a spec"; 0.14 ships repair (a), a warning) (S1's follow-up: the 0.14 review round, 2026-12-25, the species report's C1, repair (b), read at `3553ff68`) · **Owner** enricher (`pass_species.require_species`, `SpeciesDecline`, the gated passes), docs (ENRICHER.md's "Which species a pass covers") · *related* RM667, RM683, RM685, D31, `@warning-text-is-api`

**What happens.** The species gate reads only a **stated** taxon: `pass_species.py:152` reads `raw.get("species")`,
and `:157` refuses only when `species is not None` (at `3553ff68`). A module whose `genome_build` is a non-human
assembly and which states no species is valid in 0.14 (its only species warning is `missing species. Add 'species:
9615'`), and every gene-symbol pass writes human facts into it. The format reads the same module otherwise: from the
0.14.0 stamp on, `species_from_fields(species=None, genome_build="ROS_Cfam_1.0", compiler_version="0.14.0")` returns
`species=9615 source='genome_build'`.

**Evidence** (the 0.14 review round, 2026-12-25, the species reviewer, run on real data). `dog_nosp` is
`reference_examples/fgf5_dog_long_hair` with its `species` and `species_name` lines deleted and `genome_build:
ROS_Cfam_1.0` kept; `validate` prints `valid`. `just-dna-enricher gene-metrics <dir> --offline` exits 0 with `rows: 1
genes covered: 1 sources: ['gnomad']`, and `gene_metrics.csv` gains the **human** FGF5 row (`ENSG00000138675`,
`ENST00000312465`) from the local gnomAD constraint snapshot. The same command on the module stating `species: 9615`
exits 1 with `REFUSED: gene-metrics (enrich_gene_metrics) cannot use gnomAD for stated species 9615.` The dosage pass
behaves the same (a ClinGen-shaped line the reviewer wrote; the pass behaviour is real). Run: `gene_metrics.py:294`,
`clingen.py:285`. Read only, the same mechanism with no build check found: `gene_validity.py:464`,
`identifiers.py:1663`, `strchive_validity.py:31`, `ld_pairs.py:571`, `gwas.py:941` (rsID-keyed, so a dog rsID likely
answers absent; unverified). `enrich`'s build-free human checks online are unproven. `opentargets.py:279` skips rows off
GRCh38, so it is not an instance. Not a regression: 0.13 gave every module human facts.

**What 0.14 does about it.** The pm took repair (a) for 0.14: each gated pass warns once, naming the assembly's taxon,
the source, and the species line to add, with a § 4 known issue. RM667's refusal of a warning where the species is
**stated** stays. Whether the pass should refuse was left to this item, and is decided below: it refuses.

**Why it needed a decision.** Repair (b) changes D31's reading of a spec, and the record points both ways:

- D31 rejected "the field alone" because a dog module "would be given human gene scores", which is what happens here.
- D31 also says "All pre 0.14 modules are considered homo-sapiens w/o exception", and rejected refusing a spec that
  leaves out either key before 1.0 (Principles 3 and 8). A spec directory carries no compiler stamp, so the enricher
  cannot tell a pre-0.14 spec from a 0.14 one, and `genome_build` was free text in 0.13: a 0.13-valid spec could name
  `GRCm38`, and D31 calls it human.
- RM667 decided "The gate reads the stated species only … and infers no species from a build", and ENRICHER.md says
  "Neither the assembly nor a build override supplies a taxon".
- PROPOSAL_0_14 §12 asserts the non-human builds are ones "nothing published declares"; the reviewer did not check
  that. The pm's F1 ruling measured it on 2026-12-25: all 664 module versions the registry and polygon list, and the
  15 manifests in `just-dna-seq/annotators`, are GRCh38.

Candidates (the reviewer left the choice to the lead; it turns on D31, so the sizing decides it):

1. **Refuse, inferring the taxon from the build in `require_species`** (repair (b)). Then `enrich` reaches RM683's
   placement. Costs: every human pass refuses a 0.13-valid spec on a non-human build string, against D31's "pre-0.14
   is human"; `SpeciesDecline.species` and the message "for stated species N" are documented as the stated taxon, so
   both need rewording; `enrich` starts asking Ensembl and writing rows for these modules; it reverses RM667's
   recorded decision. Half a day or more, with tests.
2. Keep 0.14's warning as the answer, and close this item with the reason recorded beside RM667's.

**Decided (the pm, 2026-12-25):** **refuse, without inferring the species.** When the build is a known non-human assembly and `species` is not stated, a human-only pass refuses and names the line to add. It asks for the species and never sets it, so `SpeciesDecline` keeps its meaning and `enrich` asks nothing new. RM667's reason holds here too: the rows would be wrong, and a warning beside wrong rows is not enough. D31 reads a module **compiled** before 0.14 as human, and no published one is on such a build (664 versions measured). Listed under Behaviour changes. This replaces 0.14's warning.

**Built (2026-12-25, on the `0.15` branch).** Human-only passes now refuse an omitted or null
`species` on a known non-human assembly before reading tables. The refusal names the source and
the species line to add. The assembly supplies no `SpeciesDecline`, so `enrich` stops without
asking Ensembl. The early CLI checks use the same gate. Stated taxa, species-neutral passes,
compiler validation and the reading of older artifacts are unchanged.

**Residuals**: none. The two doc rows the build named (the upgrade note's Behaviour changes row and
ENRICHER.md's `SpeciesMismatch` exception row) were written by the lead in the same landing.

## RM707 — the compiler still reads a GRCh38 locus on an alt, patch or decoy contig from `resolution.csv` as a placement, so a stale pre-RM400 row copies a variant onto a contig no build names

**Severity** medium · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round: C1's other half, a corrected derivation; 0.14 ships the narrow repair) (C1's second step: the 0.14 review round, 2026-12-25, the compiler report's C1, read at `3553ff68`) · **Owner** compiler (`resolution.usable_loci`, the one-to-many expansion), docs (the next upgrade note's corrected derivations) · *related* RM400, RM666, `@resolution-reversible`, `@unreachable-not-absent`, `@warning-text-is-api`

**What happens.** RM400 (0.8.1, CHANGELOG 2026-11-07) stopped live REST writing placements on GRCh38 patch and alt
contigs, and `enrich --rederive` leaves recorded ones out. The compiler's resolution read does not follow:
`usable_loci` (`resolution.py:749` at `3553ff68`) treats such a row as a locus, and the one-to-many expansion copies
the variant onto it. 0.13.1 published those copies: extra `weights.parquet` rows keyed `HSCHR17_2_CTG5:543860:C:A,T`
beside the chr17 rows. In 0.14 the post-resolution contig check (RM666) refused these modules; the pm took the narrow
repair for 0.14 (a filled contig is refused only when another build names it, so these compile as in 0.13.1, copies
included). This item is the second step the reviewer proposed.

**Evidence** (the 0.14 review round, 2026-12-25, the compiler reviewer, run). A sweep over the 8
`/sources/modules_dogfooding/work/*` modules and the 5 `data/output/corrected_modules/*`: `work_aggression_anger_snps`
and `work_risk_impulsivity_snps` compile under 0.13.1 and carry alt-contig loci (`HSCHR17_1_CTG5`, `HSCHR17_2_CTG5`,
`HSCHR3_4_CTG1`) in `resolution.csv`, for example
`rs2261201,rs2261201,HSCHR17_1_CTG5,509430,C,"G,A",GRCh38,1,,,,ensembl-rest,ensembl,resolved,,,live,`. Every affected rsID
also has a primary-assembly locus (rs2106785, rs70600, rs2261201, rs17650842, rs17661015, rs62055701, rs62062288 on 17;
rs1694933 on 3). Both files were last committed on 2026-08-21, before 0.8.1; that they came from pre-RM400 live REST is
an inference (`source=ensembl-rest`, `fetched_at` empty). A grep over every `resolution.csv` under the dogfood modules,
`data/` and `reference_examples/` finds only these two. Plain `enrich` was not run, so it is not shown to drop them.

**Why it matters.** A module carries rows on contigs that no snapshot and no consumer's call set will ever name,
because a lookup from before RM400 left them in its sidecar, and nothing tells the author to re-derive.


1. **Drop off-primary GRCh38 loci at `usable_loci`, with one counted warning naming `resolution.csv` and `enrich
   --rederive`** (recommended, the reviewer's and the pm's): RM400's rule on the compiler side. It is a corrected
   derivation: rows leave `weights.parquet` and `artifact.digest` moves on such modules, so the upgrade note declares
   it. The warning text is an API once published, and a new code is a closed member to declare.

**Decided (the pm, 2026-12-25):** candidate 1, with one new warning code. Declared under Corrected derivations.

**Built (2026-12-25, on the `0.15` branch).** `usable_loci` skips GRCh38 alt, patch and decoy rows
before fill and expansion. Both commands count them once under `resolution_off_primary` and name
`enrich --rederive`. The sidecar and the facts carried for reverse stay intact. A key with only
off-primary loci supplies no position. The existing wrong-build refusal still applies. The upgrade
note records the corrected derivation and the old-reader break.

The build named one gap, built by the lead in the same landing: allele membership
(`allele_checks._membership_evidence`) still read the skipped rows, so at rs2261201, whose primary
locus has C/G/T, the A on `HSCHR17_1_CTG5` let an A/C genotype or a study effect allele A pass
strict compilation. An off-primary row is no membership evidence now.

**Residuals**: none.

## RM708 — diplotype disagreement is judged on `conclusion` text, which CPIC drafts write with the pair's own name, so two pairs with one phenotype always disagree

**Severity** medium · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round; 0.14 ships a § 4 known issue) (C2: the 0.14 review round, 2026-12-25, the compiler report's C2, read at `3553ff68`) · **Owner** compiler (`table_checks._rows_disagree`, `table_checks._pairs_disagree`, `diplotype_ambiguities`) · *related* RM669, RM266, RM625, `@the-signal-may-already-be-firing-with-the-wrong-words`

**What happens.** `_rows_disagree` and `_pairs_disagree` (`table_checks.py:505`, `:510` at `3553ff68`) compare
`(conclusion, phenotype, direction, clin_sig)`. A CPIC draft's phenotype rows carry `conclusion = "CYP2C19 *1/*2:
Intermediate Metabolizer"`, so two pairs with the same phenotype always disagree, even when their drug rows are
identical. The comparator predates 0.14; in 0.14 it reaches the new `open` kind, and the groups are published as data
with "withhold a call between the pairs of any group".

**Evidence** (the 0.14 review round, 2026-12-25, the compiler reviewer, run offline).
`reference_examples/cyp2c19_star_alleles` re-drafted (`just-dna-enricher draft --gene CYP2C19 --offline --use
non-commercial --cpic-cache data/caches/cpic`) added 3 open rows and withheld 2, as documented. Its 0.14 compile lists
3 `open` groups (`*1/*2 fits *11/*2`, `*1/*35 fits *15/*35`, `*1/*4 fits *17/*4`); every pair is Intermediate
Metabolizer with the same clopidogrel rows, so all three differ only in the conclusion text. On CYP2D6 drafted offline,
102 of 228 `open`, 10 of 15 `phase` and 154 of 243 `identical` groups differ only in conclusion text.

**Why it matters.** It withholds too much and never gives a wrong call: a consumer following the field withholds the
phenotype for an unphased `*1/*2` in a re-drafted CYP2C19 module. Until the fix, 0.14's § 4 tells a consumer to compare
the pairs' `phenotype`, `direction` and `clin_sig` before withholding.

Candidates (either moves only derived warning counts and `diplotype_ambiguities`, and no public name):

1. **Judge disagreement on `(phenotype, direction, clin_sig)`**, falling back to `conclusion` only where a context
   states no phenotype (listed first by the reviewer, and the comparison 0.14's known issue tells a consumer to make).
2. Mask the pair's own names out of the conclusion before comparing.

**Decided (the pm, 2026-12-25):** candidate 1. A corrected derivation, and it ends 0.14's known issue.

**Built (2026-12-25, on the `0.15` branch).** All three kinds compare `phenotype`, `direction`
and `clin_sig` within shared contexts, falling back to `conclusion` where no phenotype is stated.
An `identical` subgroup is checked independently of the wider `phase` group. Validate and compile
use the same result for warnings, and compile publishes the corrected groups. No pair names are
masked and no authored cells, parquet columns or public names changed.

**Residuals** none.

## RM709 — a `phase` rule in `meta.csv` skips the `min_count` reachability check, so a phased rule that can never hold passes silently, `strict` included

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, the 0.14 review round) (C3: the 0.14 review round, 2026-12-25, the compiler report's C3, read at `3553ff68`) · **Owner** compiler (`meta.build_meta`) · *related* RM28, `@parity-by-check`

**What happens.** In `meta.py`'s `build_meta`, the `if row.phase is not None:` branch (the phase gene and contig
checks) is followed by `elif row.min_count is not None …`, the `meta_count_unreachable` check. `MetaRow` forces
`min_count=2` on every phase row, so a phase row never reaches it.

**Evidence** (the 0.14 review round, 2026-12-25, the compiler reviewer, run). `hart_2013` plus one rule, `min_count=2,
phase=trans, members=variants[rs12913832 A/G] & variants[rs12913832 G/G]`, one distinct variant: valid with no warning
in default mode, and valid with no error under `--strict`. The same rule with `phase` empty warns `meta.csv line 18:
min_count=2 exceeds the 1 distinct matched variant(s). This rule can never hold.` and is refused under `--strict`
(`{'meta_count_unreachable': 1}`).

**Why it matters.** The published rule evaluates to "not satisfied", which is right for what was authored, but the
authoring defect goes unflagged where the same rule without `phase` is refused.


1. **Run the reachability check for phase rows too: make the `elif` an `if`** (recommended, the reviewer's). No public
   name moves.

**Decided (the pm, 2026-12-25):** candidate 1.

**Canceled (2026-12-25, the pm, 655038932): the finding's premise is refuted.** One target on both gene copies
satisfies `in_trans` (RM28), so a phase rule with one distinct variant is reachable. Candidate 1 was tested and
reverted; what lands on the `0.15` branch is the build's regression test and a COMPILER example pinning that reading.
The regression test compiles the Hart example above
and reads the counted allele from `meta_rules.parquet`. Both matches target `G`. For that one site,
`in_trans` returns true for `G/G` and false for `A/G`, as [the phase rule](SCHEMAS.md#ordered-and-counted-rules-014)
requires. With `phase` blank the distinct count is unreachable. Changing `elif` to `if` also refused
the existing single-target PALB2 and Y PAR rules under `--strict`. The change was tested and
reverted because it breaks valid 0.14 rules under Principle 3.

**Residuals** none.

## RM710 — the enricher's cache resolvers export every key of the nearest `.env` into a host's process by default

**Severity** medium · **Status** open — **a minor, decided: 0.15** (the pm, 2026-12-25) (S278, just-dna-lite's correspondence-winternewt from its lead's diagnosis, 2026-12-25, enricher 0.13.1 and `0.14`'s tip) · **Owner** enricher (`locations.load_env`, the `resolve_*_reference` / `default_*_cache_dir` resolvers and their internal callers) · *related* RM301, S124, `@credential-where-read`, `@test-no-credential`

**What happens.** `locations.load_env()` runs `find_dotenv(usecwd=True)` and `load_dotenv()` on the first `.env` found
walking up from the working directory, exporting every key into `os.environ`. The cache resolvers call it by default:
49 functions take `load_dotenv_file: bool = True` (counted on main). A host calling the enricher from a worktree inside
its main checkout gets the main checkout's `.env`; from a checkout with none, whatever `.env` sits above it on the
machine. just-dna-lite's suite saw the main checkout's keys exported during collection, and its tests of its own
bounded `.env` loading failed only in the full run. Passing `load_dotenv_file=False` at the host's own calls does not
reach the enricher's internal calls (on `0.14`: `clinpgx.py:448`, `acmg.py:682`, `civic_draft.py:770`,
`clinvar_draft.py:811`, `download.py:1858`, and the command entry points), so an `enrich` pass in a host still climbs.

This is the repository's own rule broken: `@credential-where-read` says to read a value with `env_value`, "never
`load_env()` — that exports the whole `.env` into the host's environment", and `env_value` already reads one variable
from the nearest `.env` without exporting the file. The resolvers kept the exporting path for cache variables.

Candidates:

1. **Read only the lane's own variable, export nothing** (recommended): each resolver reads its `env_var` through
   `env_value` (process environment first, else the nearest `.env`), and `load_env` is called by no library path.
   What a caller sees for its cache variable is unchanged; no unrelated key reaches the host. A guard walks the
   package for `load_env(`/`load_dotenv(` outside the command entry points.
2. Default `load_dotenv_file` to `False` and load the `.env` only in the command entry points. Cost: a library caller
   relying on a cache path set only in `.env` loses it, a behaviour change the pm judges for a minor.
3. Keep the default and stop the climb at a project root. Cost: still exports the host's unrelated keys when the host's
   own `.env` is the one found.

**Meanwhile.** just-dna-lite loads its own bounded `.env` first and passes `load_dotenv_file=False` at its own calls.

**Decided (the pm, 2026-12-25):** candidate 1. The change is minor-legal: a caller's cache variable reads as before, no signature moves, and `load_env` stays public. Listed under Behaviour changes, since a host may have leaned on the exported keys without knowing it.

**Built (2026-12-25, on the `0.15` branch).** Cache resolvers and default directories read the lane
and base settings through `env_value` without exporting either or any unrelated key. Status and
verification read the override independently so they still report the directory inspected.
`load_dotenv_file=False` bypasses the file. No signature changed and `load_env` remains an explicit
opt-in. The tests walk the cache registry and guard the library against calls to either exporter.
The shared reader's interpolation rules and the upgrade note's Behaviour changes table were outside
this build's edit scope.

The upgrade note's Behaviour changes row and the AGENT_NOTES lines still describing the export were
written by the lead in the same landing.

**Residuals** RM719 (interpolation inside a `.env` value takes the file's variable before the process's,
filed on `main`).

## RM711 — `alphagenome check` with a key and no Atlas client still records `offline`, whose gloss says the run had no egress

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25: beside RM689, whose `no_credential` is not released yet) (RM689's residual, found by its Codex build and the lead's read, 2026-12-25, on the `0.15` branch) · **Owner** format (`VALID_VERIFICATION_SKIPS`), enricher (`alphagenome_check.check_variant_impact`'s no-client branch, `cli.alphagenome_commands._atlas_client_or_none`) · *residual of* RM689 · *related* RM242, RM254, `@unreachable-not-absent`, `@specific-rejection`

**What happens.** RM689 gave a missing `ALPHAGENOME_API_KEY` its own skip, `no_credential`. The no-client branch it
changed is reached four ways, though (`_atlas_client_or_none`'s own docstring lists them): no usable key, the `[atlas]`
extra not installed, the bindings not generated or the runtime protobuf older than the gencode (RM254), a failed
`connect`; plus a Python caller passing no client and no factory. RM689's premise ("this branch is the only one a
missing credential reaches") read the branch as the key's. As built, the record says `no_credential` only when the key is
unusable, and every other absence keeps `offline`, the false statement RM689 named: the run had egress, and what clears
it is a package install, a `generate`, or the service answering. Only `detail` tells them apart.

**What is wanted.** Each absence recorded under a member that names what clears it: a failed connect is `unreachable`
(asked, never answered) where the pass can know it; an absent or unloadable client library needs a member of its own (or
a decided existing one). The pass sees only `client is None`, so the reason has to travel with the absence (the factory
returning a reason, or `client_absence()` consulted at the branch), never inferred from the environment alone.

**Decided (the pm, 2026-12-25):** a failed `connect` records the existing `unreachable`. One new member, `no_client` ("the
check needs a client the run could not load or was not given"), covers the missing extra, the unusable bindings and a
caller that passes neither a client nor a factory; `detail` says which. `no_credential` stays the unusable key's, and
`offline` is left for a run that really had no egress. The factory hands the reason back with the absence.

**Built (2026-12-25, on the `0.15` branch).** The CLI factory returns the skip and its diagnosis
when it cannot supply an Atlas client. The check prints that diagnosis and records it in `detail`.
A failed connection records `unreachable`, an unusable key records `no_credential`, and a client
that could not load records `no_client`. A Python caller supplying neither a client nor a factory
and a factory returning `None` also get `no_client`, with distinct explanations. The check leaves
the per-allele reasons and snapshot intervals unchanged. Only an offline run records `offline`
for refinement. Earlier records are not rewritten.

The lead rewrote RM689's Behaviour-changes row to the skips as built, and made the factory's absence public as
`alphagenome_check.ClientAbsence` (it is in `check_variant_impact`'s signature), listed in the upgrade note's new names.

**Residuals** none.






## RM713 — `gwas-summary-stats` prints every read and every unread study on its own, uncapped

**Severity** low · **Status** open — **a patch, decided: 0.15** (placed by the pm, 2026-12-25: it groups by RM691's causes, which 0.15 adds) (RM691's residual, found by its Codex build, 2026-12-25, on the `0.15` branch) · **Owner** enricher (`cli.pass_commands.gwas_summary_stats_`) · *residual of* RM691 · *related* RM409

**What happens.** The command joins every read study into one line and prints one line per unread study, with no cap,
while the pass's own report and the strict refusal already cap through `examples()`. A run over many studies floods the
terminal with the one list the house elsewhere bounds.

**What is wanted.** The command's read and unread lines go through `examples()` with their totals, and the unread line
carries each study's `unread_reasons` member beside its sentence, grouped by reason (a per-row line needing collapsing
is grouped by reason, never by row).

**Decided (the pm, 2026-12-25):** as wanted, on the `0.15` branch.

**Built (2026-12-25, on the `0.15` branch).** The command uses `examples()` for the read list and
for each group of unread studies. It gives the read total and each reason's share of the unread
total, keeping the method or explanation beside each accession shown. Only the command's display
changed. The pass, its full result and the strict refusal are unchanged.

Both of this build's residuals were built by the lead in the same landing, each with a test that failed first: the
refusal of malformed accessions shows capped examples and their total, and each of the command's variant lists states
its total beside its examples.

**Residuals** none.

## RM714 — `cache rebuild clinvar` reads the monthly VCV XML, so a refresh can take back `assertion_method` answers the published copy already gives

**Severity** medium · **Status** open — **a patch, decided: 0.15** (found and sized by the pm, 2026-12-25, checking the lane's rebuild before its D41 sign-off, enricher 0.14.1) · **Owner** enricher (`caches.py`'s ClinVar rebuild, `clinvar_build.download_vcv_xml`, the publish report) · *related* RM495, `@a-lane-with-two-halves-publishes-the-provenance-of-one`

**What happens.** The rebuild always downloads `DEFAULT_VCV_XML_URL`, ClinVar's monthly `ClinVarVCVRelease_00-latest.xml.gz`,
while the variants half reads the weekly VCF. Late in a month the XML is weeks older than the VCF, and may be older than
the XML behind the published copy. Nothing compares the two, and the dry run prints only `would upload 27 file(s)`.

**Evidence** (2026-12-25, the lead's rebuild against the published dataset, every row joined). The published copy's XML is
the weekly one of 2026-12-08; the rebuild took the monthly one of 2026-11-29. Of the links in both, 1,406
went from `never` to unanswered and 555 from `only`; unanswered links in all went from 1,093 to 4,561. The dataset's
label moved forward, from `clinvar_2026-12-08` to `clinvar_2026-12-21`. ClinVar serves the weekly files under
`xml/weekly_release/`, the newest that day being `ClinVarVCVRelease_2026-1220.xml.gz`.

**Why it matters.** An unanswered link stays eligible as evidence (RM495), so a method paper the published copy
excludes would be offered again as a citation, under a newer label.

**Decided (the pm, 2026-12-25):**

1. The rebuild reads the newest XML ClinVar lists, weekly or monthly, and records its address and date as today. A
   listing that cannot be read falls back to the monthly file and says so.
2. The dry run and the publish compare `vcv_xml_release_date` with the published `release.json`. An older one is
   refused, naming both dates; a published date that could not be read is reported as unknown, never as fine.

Rejected: only documenting `--vcv-xml-url`, which leaves the refresh dependent on someone remembering it.

**Built (2026-12-25, on the `0.15` branch).** The rebuild chooses the newest dated VCV link in the
monthly and weekly listings, reports a fallback to the monthly file and records the URL it used and
the release date the XML states. The shared publisher and its rehearsal refuse a regression against
the destination's citations block, naming both dates. An unknown date is reported and leaves the
comparison undecided. The standalone citations download keeps its monthly default and explicit URL
option. No published snapshot was changed.

The lead probed both live listings (2026-12-25): the monthly directory names its file by month only
(`ClinVarVCVRelease_2026-12.xml.gz`), so the build's day-only pattern found no monthly release and every real run
fell back to the monthly file. Fixed in the same landing: a month-only name is dated the first of its month (its XML's
`ReleaseDate` falls at the turn of the month), so a weekly file later in the month wins and one on the first ties, and
monthly wins a tie; a test over the listings' real rows failed on the build's pattern first.

**Residuals** none.

## RM715 — `model_frequencies.model_frequencies` is a public human-only function taking a spec directory with no species gate

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25, beside RM702) (RM702's residual, found by its Codex build, 2026-12-25, on the `0.15` branch) · **Owner** enricher (`model_frequencies.model_frequencies`, `pass_species.PASS_SPECIES`) · *residual of* RM702 · *related* RM667, `@registry-completeness`

**What happens.** `model_frequencies(spec, resolution, client, error, …)` is public, takes a spec directory and a
gnomAD client, and calls no `require_species`. Its only caller, `enrich_frequencies`, gates first, so the CLI is safe;
a host calling it directly on a module whose `genome_build` is GRCh38 and whose `species` states another taxon asks
gnomAD for the unplaced rsIDs (RM702's build ran it on such a fixture with an injected client, and the client was
reached). The registry walk RM702 widened follows `enrich` and the CLI passes, and this function is reached only
through `enrich_frequencies`, so the walk does not see it.

**What is wanted.** As RM702 did for `prepare_catalog_terms`: `require_species` first, before any file is read or any
host asked, an entry in `PASS_SPECIES` (under `frequencies`, gnomAD, human only), and the registry walk covering it,
so a direct call on the dog example refuses with `SpeciesMismatch`. A new refusal on a public function, listed under
Behaviour changes, so a minor.

**Decided (the pm, 2026-12-25):** as wanted, on the `0.15` branch.

**Built (2026-12-25, on the `0.15` branch).** `model_frequencies` calls `require_species` first.
Its `PASS_SPECIES` entry puts it under `frequencies` with gnomAD's human-only coverage.
The registry walk follows `enrich_frequencies` into its implementation, so the dog example
now exercises the direct call. A dog module naming GRCh38 also refuses before an injected
client sees its unplaced rsID. The signature and the earlier CLI check are unchanged.
The upgrade note's Behaviour changes table was outside this build's edit scope.

The upgrade note's Behaviour-changes row was written by the lead in the same landing.

**Residuals** none.

## RM716 — two `haplotypes.csv` rows giving one haplotype two bases at one position are read as the last row, so the ambiguity list misses pairs, silently

**Severity** medium · **Status** open — **a minor, decided: 0.15** (just-dna-lite's correspondence, 2026-12-25, reading 0.14.0's code; run and sized by the pm the same day at 0.14.1) · **Owner** compiler (`table_checks._diplotype_ambiguities`), docs (TABLES.md's `haplotypes.csv`, COMPILER.md's warning catalogue, the 0.15 upgrade note) · *related* RM669, RM266, RM694, `@specific-rejection`

**What happens.** Before 0.14 had `haplotype_open_positions.csv`, a module could say "A or G fits here" only as two
`haplotypes.csv` rows at one position. just-dna-lite reports a published one that does: `*2` at rs3758581 in
just-dna-seq/drug_response 0.1.3.
`_diplotype_ambiguities` keeps one base per haplotype and position (`by_haplotype…[variant] = allele`), so the last row
wins and the first is dropped. Nothing is said about the two rows in `validate` or `compile`.

**Evidence** (2026-12-25, run at 0.14.1 on CYP2C19's shape: `*1` G and `*38` A at rs3758581, `*2` rs4244285 A). With
`*2` given A and G as two rows, in either order, `*1/*2` and `*2/*38` get no group. With the same fact as one open
position they get one group of kind `open`. Both pairs fit one unphased genotype, so the group is right. `reference_examples/cyp2c19_star_alleles` with a second
base added for `*2` at rs3758581 passes `validate`, and no message names the two rows.

**Why it matters.** The missing group is what tells a consumer to withhold a call. just-dna-lite does not read the
field yet, so nobody is misled today.

**Decided (the pm, 2026-12-25):**

1. The computation takes every base the rows state at that position as allowed, as an open position does, so the group
   is listed whichever way the module is written.
2. One new warning, in both modes, names the haplotype, the position and the bases, and says to move them to
   `haplotype_open_positions.csv`, once the module's consumers read that table (RM694). It moves nothing itself.

Rejected: refusing the two rows (published modules carry them, Principle 3); the warning alone, which leaves a wrong
list in the manifest.

**Built (2026-12-25, on the `0.15` branch).** The ambiguity check uses all distinct plain bases
that defining rows give a haplotype at one site, in either order, through the same `open` comparison
as an explicit open position. Both commands warn `haplotype_multiple_bases` in both modes, even
without diplotypes. The compiler leaves the rows in place. Migration waits for consumers to read
the open table (RM694). The disagreement rule is unchanged.

**Residuals** none.

## RM717 — the ambiguity list does not compare `response` or `recommendation_strength`, so two indistinguishable pairs with different drug advice get no group

**Severity** low · **Status** open — **a minor, decided: 0.15** (just-dna-lite's correspondence, 2026-12-25; read on `0.15` and sized by the pm the same day) · **Owner** compiler (`table_checks._rows_disagree`) · *related* RM708, RM266

**What happens.** Two pairs one unphased genotype fits are listed only when their rows disagree. On `0.15`, since RM708,
`_rows_disagree` compares `phenotype`, `direction` and `clin_sig` within one trait, drug and clinical context, and falls
back to `conclusion` only without a phenotype. Rows that differ only in `response` or `recommendation_strength` count as
agreeing, so a reader is not told that one file fits two pieces of advice.

**Evidence.** Read from the code, not run. just-dna-lite tried 25 couples across drug_response 0.1.3, statin_response
0.3.0 and longevitymap 3.0.3; all 16 with a call agree on advice, so no published module meets this today.

**Decided (the pm, 2026-12-25):** add both columns to the compared fields. RM708 is not released, so its comparison
changes once, not twice. The build re-runs RM708's CYP2C19 and CYP2D6 drafts: if `response` text names the pair, as
`conclusion` does, every group would come back, and then only `recommendation_strength` is added.

**Built (2026-12-25, on the `0.15` branch).** The shared comparison for `phase`, `identical`
and `open` groups now includes `response` and `recommendation_strength` even when the pairs
state the same phenotype. The offline CYP2C19 and CYP2D6 drafts leave `response` empty, so
neither column needed an exception. The context key, `conclusion` fallback and authored
tables are unchanged.

**Residuals** none: the RM708 behaviour note in `INTEGRATION_0_15.md` now names both fields (the lead, in the
landing).

## RM718 — `read_associations` and `lookup_eqtl` still compare in hand-written SQL beside the `KEY_COMPARES` entries RM692 declared for them

**Severity** low · **Status** open — **a minor, decided: 0.15, candidate 1** (placed by the pm, 2026-12-25) (RM692's residual, the lead, 2026-12-25, read at 0.15 `219b43e1`) · **Owner** enricher (`gwas_catalog.read_associations`, `gtex_eqtl.lookup_eqtl`) · *related* RM692, RM454, `@anything-keyed-is-normalized`, `@registry-completeness`

**What happens.** RM692 declared `gwas_catalog` and `gtex_eqtl` in `KEY_COMPARES` and moved the four GWAS Catalog
context and link readers onto their entries. Two keyed readers were outside that build and still spell their own
compare. `read_associations` (`_ASSOCIATIONS_QUERY`) joins `linked_rsid` to a `key_rsid` probe with a plain `=`, where
the declared `_RSID` compare would also fold a bare number. `lookup_eqtl` filters `gene_id` with
`upper(split_part(gene_id, '.', 1))` and `tissue` by GTEx's own spelling in SQL it writes itself, beside the
`_GTEX_SCOPE` and `_GTEX_SITE` entries that say the same thing. Today each hand-written compare agrees with its entry
as far as the lead read; the gap is that nothing holds them together, which is the drift `key_compare.py`'s header
exists to prevent.

1. **Build both predicates and probes from `lane_compare`** (recommended), as RM692 did for the four readers, and let
   `test_every_keyed_parquet_reader_has_a_compare` reach these two call sites.

**Decided (the pm, 2026-12-25):** candidate 1. The answers must not change: the build compares both readers' output before and
after on the real lanes, and keeps the hashed probe (`@hash-the-probe`).

**Built (2026-12-25, on the `0.15` branch).** Both readers take probes and predicates from
`lane_compare`. The GWAS mapping still requires the rs prefix and hashes its batch. GTEx reads
each table's declarations after placement, with the same orientation and window rules. The
reader guard now exercises both calls. The old and new answers agreed for the sampled keys
on four local GWAS Catalog copies and for all three states on two GTEx v8 copies. No remote
route or new input spelling was added.

The `gwas_draft._notes` type error this build found (`flank` reused for a list and an int, from the lead's RM704
residual fix) was fixed on `0.15` by the lead in 9661aeb5.

**Residuals** none.

## RM719 — `env_value` interpolates `${VAR}` inside a `.env` value from the file before the process, so since RM710 a cache path built from an exported variable reads the file's copy

**Severity** low · **Status** open — **a minor, decided: 0.15, candidate 1** (placed by the pm, 2026-12-25; it lands with RM710 or before the cut) (RM710's residual, the lead, 2026-12-25, read on build/015-rm710 off 0.15 `219bcaac`) · **Owner** enricher (`locations.env_value`, `locations._cache_value`) · *related* RM710, RM301, `@credential-where-read`

**What happens.** RM710 moved the cache resolvers from `load_env()` (`load_dotenv(override=False)`) to `env_value`,
which exports nothing. The two differ in one place the build named and did not change: a `.env` value that
interpolates another variable (`JUST_DNA_PIPELINES_CACHE_DIR=${ROOT}/cache`) when both the process and the file
define `ROOT`. Under `override=False` the process's `ROOT` won inside the expansion, as it wins for a plain key;
through `env_value` the file's `ROOT` is used. So on 0.15 a host exporting its own `ROOT` gets a different cache
base than on 0.14, with no error. The same reading already applied to credentials read through `env_value`, where
interpolation is rare. Not measured on a real deployment; read from python-dotenv's two code paths by the build.

1. **Interpolate with the process first in `env_value`** (recommended): the precedence `load_env` had, for every
   caller, with a test where both define the referenced variable. 0.15 then reads a cache path as 0.14 did.

**Decided (the pm, 2026-12-25):** candidate 1. Reproduced the same day with python-dotenv: with `ROOTX` in both, `dotenv_values`
expands the file's value and `load_dotenv(override=False)` the process's. A regression 0.15 would ship, so it holds the cut.
Credentials read through `env_value` take the same precedence, which the upgrade note states.

**Built (2026-12-25, on the `0.15` branch).** `env_value` now uses python-dotenv's `override=False`
when expanding file values, without exporting them. The cache resolver keeps 0.14's choice of
directory. Credential readers now prefer even an empty export to an earlier file definition and
still use that definition when the variable is unset. The upgrade note's Behaviour changes table
was outside this build's edit scope.

The upgrade note's Behaviour changes row was written by the lead in the same landing, and RM710's CHANGELOG caveat,
which this build makes untrue, was taken out (both unreleased).

**Residuals** none.








## RM721 — CPIC is recorded as CC BY-SA with no sale, while CPIC states CC0 for its content, so its recommendations are refused commercially

**Severity** medium · **Status** open — **a minor, placed in 0.15** (the pm, 2026-12-25; which tables open waits on the maintainer's desk answer, everything else builds now) · **Owner** enricher (`licensing.CPIC_TERMS`, `cpic.py`, the `cpic` cache lane) · **Motivating case** RM282's terms-first survey, [PGX_SOURCE_TERMS](probes/PGX_SOURCE_TERMS.md) · *related* RM282, RM166, RM286, `@pgx-research-only`, `@gate-is-data-driven`, `@a-hosts-terms-are-not-its-contents-terms`

**What happens.** `CPIC_TERMS` says `CC-BY-SA-4.0`, `share_alike=True`, `commercial_use=False`, "may not be sold". So
drafting from CPIC needs `--use non-commercial`, and a module holding a CPIC row refuses a commercial declaration at
compile. ClinPGx's policy page has a section of its own, "CPIC License": CC0, and "the CPIC database and API are also
bound by these licensing and terms of use". The database repository's `LICENSE.md` has said CC0 since 2020. We read the
redirect from `cpicpgx.org/license/` as adopting ClinPGx's terms; the page it lands on states CPIC's separately.

**Not one flip for the source.** CPIC's change log says its allele definitions are updated from PharmVar's API, and
PharmVar bars sale of its content. So the terms go by table, under the default asked on the desk:

- recommendations, phenotypes, allele function and gene-drug pairs, CPIC's own curation: `CC0-1.0`, `share_alike=False`,
  `commercial_use=True`, `redistribution=True`, the attribution kept (requested, not required, as for ClinGen), the
  notice carrying CPIC's request to cite and its disclaimer;
- allele definitions (`haplotypes.csv`, `haplotype_open_positions.csv`): gated as today, the notice naming PharmVar as the
  reason, until a lawyer or CPIC says its CC0 reaches them.

ClinPGx's and PharmVar's own terms do not move. How two terms for one source are recorded (two `(source, layer)` rows, or
a second source name) is the build's to propose; the gate must read the stricter one wherever definitions are present.

**To check while building.**

- Every place that says otherwise: the docstring of `cpic.py`, the comment block in `licensing.py`, `ENRICHER.md` (the
  licence table and "CPIC is not an escape hatch"), `ENRICHING.md`, AGENT_NOTES `@pgx-research-only` with its line in
  `CLAUDE.md`, and the tests that assert the three sources share one bar.
- A module already drafted carries the old row in `licensing.csv`: what a re-run does to it, and what its author is told.
  Four reference examples carry one.
- A module mixing CPIC with ClinPGx or PharmVar rows must stay refused for commercial use, by those rows.
- The published `cpic` snapshot's own licence file and `release.json`: whether they restate the old terms, and so need a
  refresh (the pm's sign-off, D41).
- The consumers: just-dna-registry's publish gate reads these rows, and just-module-creator's skills may state the no-sale
  rule. The change gets a line in 0.15's INTEGRATION file.

**Built (2026-12-25, on the `0.15` branch).** The drafter and function check use CC0 for CPIC curation.
A non-commercial draft also reads definitions and records their restriction on a second annotation
row, `cpic_definitions`, when either definition table contributes. Keyed reads use table terms. The
full snapshot remains gated. Re-drafting reports and keeps a legacy restriction. No example, published
snapshot, downstream repository or compiler rule changed. The local snapshot and staged publication
have no licence file or terms in `release.json`, but the staged card states the old terms.

**Residuals** RM723 (the four CPIC reference examples' pre-0.15 licence rows and READMEs), RM724 (the published `cpic` dataset card). Whether CPIC's CC0 reaches the PharmVar-derived definitions is the maintainer's question on desk #1325, and the definitions stay gated until it is answered; the registry's and just-module-creator's changes are INTEGRATION_0_15's consumer lines, for the correspondence seat to send. The lead, in the landing: the lane-name branch in `CacheLane.terms_for_table` became the lane's `table_terms` field; `pgx` refuses a commercial declaration over recorded no-sale annotation rows, as `draft` does (a test that failed first; the build had deleted the old refusal test); `cpic_definitions`' attribution names PharmVar and the CC0 notice keeps to CPIC's own words; the stale no-sale sentences in CONSUMING, USE_CASES, the schema's `sources` docstring and two test comments; INTEGRATION's behaviour row and consumer lines. The roster failure the build reported was 0.15's own (2eec83af).

## RM722 — the FDA's Table of Pharmacogenetic Associations is public domain and independent of ClinPGx, and nothing drafts from it

**Severity** low · **Status** open — **a minor, parked** (the pm, 2026-12-25) · **Owner** enricher (source adoption) · **Motivating case** RM282's survey, [PGX_SOURCE_TERMS](probes/PGX_SOURCE_TERMS.md) § 2 · *related* RM282, RM166, `@pgx-research-only`

RM166 closed the direct FDA route partly because the table's page states no terms. The FDA's website policy does: the
site's text is "not copyrighted" and in the public domain unless otherwise noted. The table holds 147 rows (drug, gene,
affected subgroup, description) in three sections by strength of evidence, as HTML with no bulk file, so a lane would read
a page whose layout may change.

**Unparks when** a module author asks for the regulator's own statement as a source, or the maintainer names the zone. The
pm re-reads this at each minor's scoping. Until then CPIC covers the commercial case, and the labels cross-check (RM166)
already reads the FDA's labels through ClinPGx.

## RM723 — four reference examples carry the pre-0.15 restricted `cpic` row and READMEs saying CPIC forbids sale, which RM721 made untrue for CPIC's curation

**Severity** low · **Status** open — **a minor, decided: 0.15** (placed by the pm, 2026-12-25) (RM721's residual, the lead, 2026-12-25, read on build/015-rm721 off 0.15) · **Owner** reference examples (`cpic_gene_pairs`, `cyp2c19_star_alleles`, `cyp2c9_warfarin_grch37`, `cyp2d6_structural`) · *related* RM721, `@pgx-research-only`

**What happens.** Each of the four examples was drafted from CPIC before 0.15, so its `licensing.csv` holds one
`cpic` annotation row with the old terms (`CC-BY-SA-4.0`, `commercial_use=false`), and READMEs say CPIC's terms
forbid sale (`cyp2c19_star_alleles/README.md`: a draft is "skipped when the use is unstated"). Since RM721 the
drafter writes `cpic` as CC0 and puts the no-sale terms on a separate `cpic_definitions` row, only when a definition
table contributes; it keeps an old row on a re-draft and says so. The examples therefore teach the old shape. Their
manifests stay correct (no example is sellable, since each holds definitions), so nothing is wrong at compile.

**What a fix would do.** Re-draft each example under 0.15 in a fresh spec (or rewrite its licence rows to the two-row
shape) and correct the README sentences. Each re-draft moves the example's digests and release records, so it is a
minor's work and the release records must be re-measured in the same commit.

**Sized, the pm, 2026-12-25: re-draft, never rewrite the rows by hand**, since INTEGRATION_0_15 tells every author the same.
Three corrections to the text above. `cyp2d6_structural` holds no `haplotypes.csv`, so "each holds definitions" is not
true of it: the build reads which CPIC tables it drew on, and if none is a definition its manifest bars sale for nothing
today and opens. `cyp2c9_warfarin_grch37` also carries a `clinpgx` row and stays no-sale whatever CPIC's rows say. Any
cell an author added by hand is carried across the re-draft and compared. It is built last, before the cut: the
maintainer's answer on which CPIC tables open could still move the shape.

**Built (2026-12-27, on the `0.15` branch).** Re-drafted all four examples offline against
`cpic_snapshot_b0ffd4c6f010` and compared the results with the curated tables. The CYP2D6
activity bins use only CPIC's CC0 curation, so that manifest now allows commercial use.
The other three carry the separate no-sale `cpic_definitions` row. The warfarin example
keeps its ClinPGx row too. Only `sources.parquet` moved in each artifact. The original
curation, resolution evidence and attestations stay in place. The lead measures the release
records at the cut.

One departure from "re-draft, never by hand", in `cyp2d6_structural`: its README's command (`draft --gene CYP2D6 --offline`) writes `declared_use=unstated` and a `draft_digest` over an `allele_function.csv` the example does not ship, and `--use non-commercial` would also draw the definitions. So its one `cpic` row was written by the enricher's `record_source_terms` with the author's `non_commercial` declaration and no digest, as its README says. In the other three, the filtered allele-function tables matched the curated ones byte for byte. The build's two doc residuals (REFERENCE_EXAMPLES § 9c's clopidogrel rows, `--use non-commercial` in the gene-pair draft line) were fixed by the lead at landing.

**Residuals** none

## RM724 — the published `cpic` snapshot's dataset card states the old CC BY-SA no-sale terms for all of CPIC

**Severity** low · **Status** open — **a minor, decided: 0.15, at the cut** (placed by the pm, 2026-12-25) (RM721's residual, the lead, 2026-12-25, read on build/015-rm721 off 0.15) · **Owner** enricher (`cpic publish`, the `cpic` cache lane's card) · *related* RM721, D41, `@release-json-provenance`

**What happens.** RM721 records CPIC's curation as CC0 and its allele definitions as no-sale (`cpic_definitions`).
The staged publication's README, the dataset card on Hugging Face, still states the old single CC BY-SA no-sale
terms for every table; neither the local snapshot nor its `release.json` carries a licence file or terms. The card
errs on the strict side, so no reader is misled into a use CPIC forbids, but it no longer matches the enricher.
Live publication was not read (the build ran offline).

**What a fix would do.** Read the live card, then rebuild and publish the lane once 0.15's enricher states 0.15.0,
with a card naming both terms by table. A refresh of a published lane is covered by D41 on the pm's written sign-off
(lane, release label, a dry run's file count, the reason).

**Sized, the pm, 2026-12-25.** The card's text is built and tested in 0.15 before the cut; the upload follows it. The pm
signs off on a dry run whose rows are compared with the published copy and whose card names CC0 for the curation tables
and PharmVar's bar for the definition tables, by table name.

**Built (2026-12-26, on the `0.15` branch).** Both CPIC publish routes (`cpic publish`, `cache rebuild --publish`)
stage a README from the planned parquet files and the lane's terms for each table, written by
`CacheLane.dataset_card` and passed as `dataset_card=` to the public publishers; the card had been staged
by hand before, and no publisher wrote one. The rehearsal shows the card and counts it in the upload.
Tests against an in-memory Hub check the card's rows against `terms_for_table` for every table, the
unchanged snapshot bytes, and that withdrawing `table_terms` moves the card. Built under desk #1325's
default (option 1). The lead, in the landing: the card is keyed on the lane's `table_terms` rather than
its name, and the CLI goes through the public publishers rather than the private runner. The live card
was neither read nor replaced: reading it, the 0.15.0 rebuild, the pm's D41 sign-off and the upload are
this item's own steps at the cut (its **Sized** line), so it stays open until they are done.

**Residuals** none.











## RM727 — `alphagenome check` says `no_client` for every unrefined variant while its record names the real skip

**Severity** low · **Status** open — **a minor, decided: 0.15, before its cut** (placed by the pm, 2026-12-25) (S279, just-dna-registry's correspondence, 2026-12-25, its question 5, read at origin/0.15 11806eca) · **Owner** enricher (`alphagenome_check.check_variant_impact`'s no-client branch) · *residual of* RM689, RM711 · *related* `@answered-is-not-absent`, `@two-vocabularies-that-do-not-meet-withhold`

**What happens.** On the no-client branch (`alphagenome_check.py`, the `isinstance(supplied, ClientAbsence)` arm)
`result.unanswered` gets `(label, "no_client")` for every straddling variant, while the record written beside it is
`skipped(CHECK, supplied.skip, …)`: `no_credential` for an unusable key (RM689), `no_client` for a missing extra,
bindings or supplied client, `unreachable` for a failed connect (RM711). So one run states two different reasons for
one absence, and the per-variant word for a missing key or a failed connect is the closed member that RM711 gave a
narrower meaning (*no client could be built*). The `--offline` branch is consistent: both say `offline`.

**How it came about.** RM689's build kept "per-variant `no_client` … unchanged" on purpose, when `no_client` was only
the pass's own word. RM711 then made `no_client` a closed `VALID_VERIFICATION_SKIPS` member with its own gloss, and
the per-variant string now reads as that member.

**Candidates.**
1. **The per-variant reason is `supplied.skip`** (recommended): one reason per absence, the same word in both places,
   as the offline branch already does. A reader of `unanswered` who matched `no_client` for a missing key sees
   `no_credential`; nothing published moves, since 0.15 is not cut.
2. **Keep `no_client` per variant and say so** in `CheckResult.unanswered`'s docstring and ENRICHER.md: the
   per-variant word means *no client object*, the record says why. Cost: two vocabularies that do not meet, on one
   result.

**Sized, the pm, 2026-12-25: candidate 1.** The word is new and unpublished, so nobody reads it yet. A test pins the
per-variant reason to the record's skip for every `ClientAbsence` arm, not for the missing key alone.

**Built (2026-12-26, on the `0.15` branch).** Each straddling label in `unanswered` now carries
`supplied.skip`, the same reason the check writes to `verification.json`. The CLI groups its counts
by that reason. Tests cover an unusable key, client load failures, an omitted client or a factory
returning `None`, a failed connection and a retired method. The offline path, snapshot intervals
and verification vocabulary are unchanged.

**Residuals** none.

## RM728 — RM706's refusal reaches a caller only as `SpeciesMismatch` with `declined is None`, with no code or typed cause

**Severity** low · **Status** open — **a minor, decided: 0.15, before its cut** (placed by the pm, 2026-12-25) (S279, just-dna-registry's correspondence, 2026-12-25, its question 3, read at origin/0.15 11806eca) · **Owner** enricher (`pass_species.SpeciesMismatch`, `enrich.orchestration`) · *related* RM706, RM378, RM667, `@warning-code-names-the-finding`, `@finding-loses-its-code-at-a-boundary`

**What happens.** From 0.15 a module on a known non-human assembly that states no `species` is refused by every
human-only pass and by `enrich` (RM706): they raise `pass_species.SpeciesMismatch` with `declined=None`. The same
exception with a `SpeciesDecline` means a stated taxon outside coverage. A host's gate tells the two apart only by
`declined is None`, and the registry reports that a `None` there reads in its gate as "nothing was declined", the
human module's shape on `EnrichmentResult.declined`. The refusal carries no code from `VALID_ERROR_CODES` (RM378), so
a host that keys on codes for every other refusal has to special-case this one.

**Candidates.**
1. **A typed cause on the exception**: `SpeciesMismatch.cause`, a closed member (`species_unstated` for RM706's
   case, `taxon_outside_coverage` for a decline), kept beside `declined`. Additive on the enricher; no manifest field.
2. **A code from `VALID_ERROR_CODES`** carried on the exception and on the refusal `enrich` prints, so the host reads
   it as it reads RM378's codes. A new closed member: an old-reader break listed in § 1 of the release's note.
3. **Both**, the code naming the finding and the cause field reading it for Python callers.

**Sized, the pm, 2026-12-25: candidate 1, before the cut.** The refusal is new in 0.15; once published, hosts build on
`declined is None`. `cause` is a closed `frozenset` with its validator (P6), stated at every place that raises, and a
walk over those places holds it equal to the vocabulary. The message stays as it is. Rejected: candidates 2 and 3, since a
member of `VALID_ERROR_CODES` is permanent and breaks an old reader, for a refusal that never reaches a manifest.

**Built (2026-12-26, on the `0.15` branch).** Each species gate refusal names its cause.
`SpeciesMismatch` validates it against `SPECIES_MISMATCH_CAUSES`, and a test compares the
causes at every raise site in the enricher with that set. `enrich` continues only
for `taxon_outside_coverage` with a `SpeciesDecline`. The message and `declined` are
unchanged. No error code or manifest field was added.

**Residuals** none. The build's one, the compiler and enricher versions in `INTEGRATION_0_15.md`'s introduction
(0.14.0 where the package files say 0.14.2), the lead corrected at the landing (2026-12-26).

## RM731 — a species placement that withholds an rsID says why only in its log sentence; `EnrichmentResult` carries the rsID in `unresolved` alone

**Severity** low · **Status** open — **a minor, decided: 0.16** (sized by the pm before filing, 2026-12-26, 655327530: an additive result field) (S283, just-dna-registry's correspondence for its lead, 2026-12-26, read at `origin/0.15` `4f2995ab`) · **Owner** enricher (`enrich.species_placement`, `EnrichmentResult`) · *related* RM700, RM683, `@unreachable-not-absent`, `@dont-discard-computed`, `@ref-mismatch-causes`

**What happens.** `place_species_rsids` sorts every rsID it cannot place into `withheld`, keyed by
`_withheld_reason(placement)`: mapped on another assembly only, off the assembly table's contigs, on the reverse
strand, a substitution whose reference base disagrees (RM700's check), one whose base could not be read, no nucleotide
allele. That dict is printed in one log sentence and then dropped. `EnrichmentResult` has `unanchored_rsids`,
`non_nucleotide_rsids` and `unreachable_rsids`, but nothing for these, so a caller sees the rsID in `unresolved` and
cannot tell an author which case they are in. The advice differs: a reference mismatch is permanent (fix the row or the
build), an unreadable base wants a re-run, and another assembly wants a different build.

**Candidates.**
1. **A result field keyed by a closed reason** (recommended): `EnrichmentResult.withheld_rsids: dict[str, list[str]]`,
   keyed by a closed `frozenset` of reason members (`other_assembly`, `off_contig`, `other_strand`, `ref_mismatch`,
   `ref_unreadable`, `non_nucleotide`), sorted lists, the log sentence built from the same field. A placement with more
   than one cause lists the rsID under each. Additive on the enricher's result; no manifest field, no digest.
2. **One list of `(rsid, reason text)` pairs**: rejected. The prose reason is not a key a caller can switch on
   (`@warning-code-names-the-finding`), and its counts change with the run.
3. **Fold them into `unreachable_rsids`**: rejected. A reference mismatch is an answer, not an outage
   (`@answered-is-not-absent`), and a re-run would not move it.

**Tests.** A stand-in Ensembl answer for each reason arm, each rsID under its member. The field and the log sentence
agree. A walk over `_withheld_reason`'s arms holds the vocabulary equal to them.

## RM732 — `ScoreReferenceRow.ancestry` empty has no stated meaning, so a reader cannot tell a pooled cohort from an unstated one

**Severity** low · **Status** open — **a patch, decided: part 1 in 0.14.4 if the lead has not cut it, else the patch after 0.15.0; part 2 in 0.16** (sized by the pm 2026-12-26) (S284, just-prs's lead, 2026-12-26, read on `main` `16b53c5e`) · **Owner** format (`scoring.ScoreReferenceRow.ancestry`, `vocab.VALID_SUPERPOPULATIONS`), docs (TABLES.md `score_references.csv`, SCHEMAS.md) · *related* RM681, `@absence-is-weighted-by-the-base-rate`, `@two-vocabularies-that-do-not-meet-withhold`

**What happens.** `ancestry` is optional and closed to the five 1000 Genomes superpopulations
(`AFR`, `AMR`, `EAS`, `EUR`, `SAS`). Its description says "One 1000 Genomes superpopulation. Name a sub-cohort in
cohort." Nothing says what an empty cell means. A published distribution from a pooled, multi-ancestry cohort (gnomAD
all, UK Biobank all) can only be written with `ancestry` empty, and so can a row whose author did not record the
ancestry. just-prs places a person only against references of their own ancestry, so to it a pooled row places nobody.
Another reader could take empty as "applies to everyone". Both readings are live, and the format picks neither. (Which
policy just-prs follows is the maintainer's call on their desk #1341, not this item's.)

**Part 1, a sentence (a patch proposed).** In the field's description, TABLES.md and SCHEMAS.md: an empty `ancestry`
means the reference population is **not stated as one superpopulation**. That covers a pooled cohort and an unstated
one alike, and nothing in the row tells them apart. The `cohort` label names the population. A reader must not read an
empty cell as matching any sample's ancestry. This is the three-valued rule (`None` is unknown, never a value)
written where a reader of this field will look. No validation changes.

**Part 2, telling pooled from unstated (a minor proposed).**
1. **A closed member for a pooled cohort**, for example `multi` or `pooled`, in a vocabulary of its own beside
   `VALID_SUPERPOPULATIONS`, so that `ancestry` on other tables keeps its five members. A new closed member is an
   old-reader break, listed in the release's note § 1. Empty then means unstated only.
2. **Leave it to `cohort`'s free text**: rejected as the answer, because a reader cannot key on prose.
3. **Nothing beyond part 1**: possible if no published distribution a module needs is pooled. RM681's examples and
   just-prs's report suggest one is.

**Sized, the pm, 2026-12-26 (655329090).** Part 1 is a patch, the wording as written: 0.14.4 if the lead has not cut it and it costs the cut nothing, else the patch after 0.15.0. Part 2 is 0.16, candidate 1 with the word the format already has: `score_references.csv` `ancestry` binds `pgs.VALID_TRAINING_ANCESTRY` (the five codes plus `multi`), not a new vocabulary with `pooled`. `StudyRow.ancestry` keeps its five. The case is real in our own corpus: `rs334_dosage`'s gnomAD v4.1 joint rows have `ancestry` empty, and they move to `multi` with part 2.

**Built, part 1 (2026-12-26, on `main`, the lead; cut 2026-12-27 as `v0.14.4`).** The sentence is in `ScoreReferenceRow.ancestry`'s
description, TABLES.md's `score_references.csv` section and SCHEMAS.md, pinned by
`test_scoring.py::test_empty_ancestry_states_no_superpopulation_and_matches_none` (failing first on the unchanged
description). Part 2 stays open for 0.16.

**Tests.** Part 1: the description phrase pinned. Part 2, if taken: the member accepted on `score_references.csv` and
refused on every other table that reads `ancestry`, so the shared vocabulary does not widen.

## RM733 — two small edges in 0.15's format surface: RM682's two digest routes refuse one bad allele cell with different types, and RM697's species error hides `species_name`'s own

**Severity** low · **Status** open — **a patch, decided: the patch after 0.15.0** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** format (`pgs.scoring_digest_columns`, `pgs.scoring_digest`; the species validators behind RM697) · *related* RM682, RM697, `@specific-rejection`

**What happens.** The format reviewer of 0.15's review round 1 (class C5, read at 0.15 `4cb0af04`) grouped two one-liners:

- **RM682.** For the same bad allele cell (`effective_allele=" a "`, `other_allele=""`), `scoring_digest_columns` raises
  a plain `ValueError` where `scoring_digest` raises a pydantic `ValidationError`. Both are `ValueError`s, so the
  documented contract holds, but a caller sees two different refusals for one input.
- **RM697.** An invalid `species` now also hides a malformed `species_name`'s own grammar error, not only the misleading
  "requires species" sentence: `{'species': 'dog', 'species_name': 'bad name'}` reports `species` alone. This is as
  documented ("Only the species error is raised"); the author sees the second error on the next lap.

**Evidence.** The review's scratch folder (`data/interim/review/format/` in the `015-review` worktree): `rm682_edge.py`
ran 24 edge spellings through both digest routes. 22 give the same digest or both refuse; the other two are the case
above. The report quotes the RM697 case without naming a script for it.

**What a fix would do.** The report proposes no repair for either and calls both as documented. What the patch does
with each (align the two refusals' type, or record each as intended) is for whoever builds it to state.

**Tests.** If the RM682 refusal is aligned: the two edge spellings through both routes, asserting one exception type.
If RM697's behaviour is kept: nothing new beyond the existing pin.

## RM734 — a header-widening partial draft drops a ragged row's surplus cell without a word

**Severity** low · **Status** open — **a patch, decided: the patch after 0.15.0** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** compiler (`draft.append_partial_rows`) · *related* RM693, `@draft-appends`, `@ragged-csv-row`

**What happens.** `append_partial_rows` re-reads the existing rows with `DictReader` and keeps only the header's
columns when it widens the header. A row carrying more cells than the header loses the extra cell on the rewrite, and
nothing says so. Already in 0.14.2: the bytes are identical on both trees (format reviewer, class C6, read at 0.15
`4cb0af04`). `validate` refuses such a file (`row_extra_cells`), so it is rarely drafted onto.

**Evidence.** `draft_widen.py` in the review's scratch folder (`data/interim/review/format/` in the `015-review`
worktree), run on 0.14.2 and on the 0.15 tip; the outputs `draft_old.txt` and `draft_new.txt` are identical. The
existing row `rs3,16199549,2,long row,x,surplus` becomes `rs3,16199549,2,long row,x,`. `1.0`, `0.50`, `TRUE` and a
quoted comma survive byte for byte.

**What a fix would do.** Refuse, as `append_rows` does on a load error, when `surplus_cells` finds a ragged row. A
draft then never rewrites a file it would shorten.

**Tests.** The widening case from `draft_widen.py`: a ragged existing row makes `append_partial_rows` raise a
`DraftError` naming the file and the row, and the file's bytes are unchanged.

## RM735 — `gwas-summary-stats` never prints the unreadable variants, so its counts miss their denominator

**Severity** low · **Status** open — **a patch, decided: the patch after 0.15.0** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** enricher (`cli/pass_commands.py`, the `gwas-summary-stats` summary) · *related* RM713, RM691, `@unreachable-not-absent`, `@warning-text-is-api`

**What happens.** The command prints `found` as a bare count, and prints `not_in_study` and `other_alleles` with
totals. It never prints `result.unreadable`, the variant whose window holds a ragged line and so is neither found nor
absent. It also never prints the denominator (placed variants times studies read), so a reader cannot infer the
missing variant. The result object is right; the unknown arm is lost at the display. Site: `cli/pass_commands.py:768-781`
(GWAS reviewer, class B, read at 0.15 `4cb0af04`). Already in 0.14.2: its command has the same three lines, and RM713
rewrote them without adding the fourth. A real run hits this only on a ragged harmonised line, and the logger's
"withheld … line width 1" warning counts lines, not variants.

**Evidence.** `arithmetic.py` in the review's scratch folder (`data/interim/review/gwas/` in the `015-review`
worktree), its ragged case. The result partitions correctly (`unreadable == ['GCST90448601:rs7412']`). The command
prints only `studies read: GCST90448601 (streamed) (1 total); 1 variant test(s) found, 1 row(s) in the table`, and
`command mentions rs7412: False`.

**What a fix would do.** Add `("unreadable, neither found nor absent", result.unreadable)` to the label loop, and print
placed times read beside `found`. No public surface moves; the new line is text a host may match, so its phrase is
pinned.

**Tests.** An equality between `SummaryStatsResult`'s outcome fields and the command's labels, so a new outcome field
without a line goes red. The ragged case asserts the variant is named and the denominator printed.

## RM736 — two key declarations spell their compare twice, a Python `key()` and hand-written SQL, and nothing holds the two together

**Severity** low · **Status** open — **a patch, decided: the patch after 0.15.0** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** enricher (`key_compare._GtexScope`, `key_compare._TraitIds`) · *related* RM692, RM718, `@anything-keyed-is-normalized`, `@registry-completeness`

**What happens.** `_GtexScope` takes both a `normalize` and an SQL `expression`, and `_TraitIds` re-implements
`key_curie` in SQL. Neither spelling is derived from the other, and no test compares them. `key_compare.py`'s header
says the registry exists so "the two routes cannot compare apart". `_gene_sql` is the derived pattern this should
follow: it is built from `gene_key` code point by code point. Sites: `key_compare.py:217-253` (`_TraitIds`), `:256-273`
(`_GtexScope`), `:297-305` (the two expressions), as read at 0.15 `4cb0af04` (GWAS reviewer, class C). Introduced in
0.15 (RM692, RM718).

On the cells real lanes hold, the two spellings agree. GTEx's builder writes `tissue` from the fixed 49-name roster,
where `key_text` equals `lower` on every name, and copies `gene_id` verbatim. All 11 `efo_id` cells in the fixture lane
are single CURIEs. One small regression sits on a cell no lane is known to hold: 0.14.2 matched an `efo_id` cell
`EFO_0004611,EFO_1` against the identical probe, and the tip does not. `_trait_id` (`gwas_draft.py:262`) accepts that
probe, because `CURIE_PATTERN`'s `\S+` admits a comma.

**Evidence.** In the review's scratch folder (`data/interim/review/gwas/` in the `015-review` worktree):
`trait_sql_vs_python.py`, over invented cells, gives `trait: 2 disagreement(s) over 324 pairs` (cells joined by `,` or
`;`), `gene_id: 4` (a leading space) and `tissue: 6` (a leading space, a doubled space, and `STRAẞE` failing to match
itself: `casefold` gives `strasse`, SQL `lower` gives `straße`). `trait_old_vs_new.py` gives `0.14.2=True tip=False` on
the comma-joined cell.

**What a fix would do.** First the guard, then one of two repairs: derive `_GtexScope`'s SQL from `key_text` as
`_gene_sql` derives from `gene_key` (and the trait SQL from `key_curie`), or narrow the declared normalizers to what
the SQL does. No public surface moves, unless the `described` wording changes, which is wire text.

**Tests.** In `test_key_compare.py`, over every entry of `KEY_COMPARES`: each declared compare's `predicate` selects
exactly the cells whose `members()` meet `parameter()`, over a corpus of padded, Unicode and multi-token cells.

## RM737 — eleven manifest fields carry no `since` marker; RM698 fixed two and nothing walks the manifest models

**Severity** low · **Status** open — **a patch, decided: the patch after 0.15.0** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** format (`manifest.py`, `schema/tests/test_first_seen.py`) · *related* RM698, `@a-generic-refusal-cannot-name-its-own-cause`, `@registry-completeness`

**What happens.** RM698 added `since("0.14.0")` to `ModuleManifest.gwas_summary_stats` and to `GwasSummaryStats.*`,
and its test names exactly those fields (`test_first_seen.py:400-410`, read at 0.15 `4cb0af04`). Nothing walks the
manifest models, which is the gap that item itself named (GWAS reviewer, class D). Eleven serialized fields have no
marker, all first seen at v0.12.0: `ModuleManifest.scoring`, `Scoring.analytic_models`, `.bound_models`,
`.catalog_terms_signature`, `BoundScore.alteration`, `.catalog_identical`, `.effective_signature`, `.pgs_id`,
`.redundant`, `.scoring_digest`, `Compilation.resolution_misses`. They postdate the convention: manifest fields
already carry markers for 0.10.0 (5) and 0.13.0 (1). Already in 0.14.2; markers are model metadata and can be added
at any time. RM698's own markers are right against the tags.

**Evidence.** `manifest_since.py` in the review's scratch folder (`data/interim/review/gwas/` in the `015-review`
worktree) compares each manifest model's fields with tags v0.10.0 through v0.14.2. It also lists
`SpeciesResult.species` and `.source`; the reviewer excluded them because no manifest serializes `SpeciesResult`.

**What a fix would do.** Add the eleven markers. No public surface moves.

**Tests.** Extend `test_first_seen` to walk every `BaseModel` that `ModuleManifest` reaches, with first appearance
measured from the tags, as the authored walk does: an equality over the walked set, so a new manifest field without a
marker goes red.

## RM738 — `stream_to_file` takes a resumed 206 that omits the validators as a match, so a changed file can be joined from two versions

**Severity** low · **Status** open — **a patch, decided: the patch after 0.15.0** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** enricher (`net.stream_to_file`, `net._suffix_size`) · *related* RM690, `@a-failed-fetch-is-not-a-no-op`, `@client-exception-contract`

**What happens.** `_suffix_size` (`net.py:799`, read at 0.15 `4cb0af04`) reads `headers.get("ETag", etag)` and
`headers.get("Last-Modified", last_modified)` (`:801-802`). A 206 with no `ETag` therefore defaults to agreeing with
the first response's. If the host ignores `If-Range` and the file changes at the same length mid-download, the old
prefix and the new suffix are joined into one file, with a self-consistent SHA-256. HTTP's range rules ask a 206 to
repeat the `ETag` a 200 would carry (not necessarily `Last-Modified`); the comment at `:800` says any validator may be
omitted (lanes reviewer, class L2). Introduced in 0.15. It takes three host faults together: `If-Range` ignored,
validators dropped on the 206, and a same-length change mid-transfer. No lane's host was shown to do this, and the
parquet footer, gzip CRC and manifest checks downstream catch most mixed files.

**Evidence.** `rm690_resume_probe.py` in the review's scratch folder (`data/interim/review/lanes/` in the `015-review`
worktree), over MockTransport. The 200 is `ETag "v1"`, cut at byte 500.

```
case A: requests=2 range_sent='bytes=500-' if_range='"v1"' -> file is MIXED (old prefix + new tail); sha256 matches file: True
case C: requests=3 range_sent='bytes=500-' if_range='"v1"' -> file is NEW; sha256 matches file: True
```

A server that repeats the old validator cannot be told apart by any client, so it is not part of this item.

**What a fix would do.** The pm's ruling: **only a matching strong ETag on the 206**. The reviewer's repair: when the
first response carried a strong `ETag`, require the 206 to carry the same one, and treat a missing one as a mismatch,
so the download restarts. The reviewer also keeps `Last-Modified` as it is, because `test_stream_resume.py:95` pins a
date-validated resume whose 206s carry no date, a compliant shape. Whether the ruling leaves that date-validated
resume (a first response with no strong `ETag`) standing is for the build to state against the ruling. Fix the comment
at `:800`. No public surface moves.

**Tests.** Add the omitted-validator case (case A) to `test_stream_resume.py`'s parametrization: it restarts with a
truncated file and a fresh hasher, and the result is the new file whole.

## RM739 — CPIC's CC0 table terms are granted by exclusion, so a new table in the lane would read as CC0 with no test going red

**Severity** low · **Status** open — **a patch, decided: the patch after 0.15.0** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** enricher (`caches.CACHE_LANES`, the `cpic` lane's `table_terms`) · *related* RM721, `@licensing-as-data`, `@pgx-research-only`, `@registry-completeness`

**What happens.** `CacheLane.table_terms` for `cpic` is every `KEY_COMPARES["cpic"]` table except
`allele_definitions` (`caches.py:1441-1445`, read at 0.15 `4cb0af04`). The test derives the same exclusion
(`test_cache_lanes.py:319-321`). A new PharmVar-derived keyed table added to the lane would therefore gate on CC0 under
a commercial keyed read, with no test going red: it fails open on the licence axis (lanes reviewer, class L5).
Introduced in 0.15. No such table exists today: of the five tables `cpic_build.py:95-140` writes, only
`allele_definitions` holds definitions.

**Evidence.** Read, not run: the lane's `table_terms`, its test, and the five tables in `cpic_build.py`.

**What a fix would do.** The pm's ruling: **the four CPIC tables named (genes, alleles, diplotypes,
recommendations), a table outside them refused**. Name the CC0 tables explicitly as those four, so a table neither
named CC0 nor named restricted is refused rather than read. No public surface moves.

**Tests.** An equality that `KEY_COMPARES["cpic"]` is the disjoint union of the four CC0 tables and the restricted
ones, so a new table must be classified before it can be read; and a commercial keyed read of a table outside the four
refused.

## RM740 — four small lane defects from 0.15's review: `ClientAbsence` takes any string, a licence pin checked for presence only, a rebuild remedy naming the monthly XML, a stale comment

**Severity** low · **Status** open — **a patch, decided: the patch after 0.15.0** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** enricher (`alphagenome_check.ClientAbsence`, `upload._snapshot_plan`, `caches._rebuild_clinvar`, `clinpgx.py`) · *related* RM711, RM705, RM714, RM712, `@vocab-separator-slip`, `@publisher-allowlist-derived`

**What happens.** The lanes reviewer of 0.15's review round 1 (class L6, read at 0.15 `4cb0af04`) listed these, all
introduced in 0.15:

- **`ClientAbsence` takes any string** (`alphagenome_check.py:583`). A host factory returning `skip="bogus"` escapes
  `check_variant_impact` as a pydantic `ValidationError` when the record is built, not as `VariantImpactError`.
- **The publisher checks a licence pin for presence only** (`upload.py:1566`). A `LICENSE.txt` edited after the build
  publishes under a `license_sha256` that no longer matches it.
- **The rebuild's remedy names the road RM714 did not fix.** On a failed citations half, `_rebuild_clinvar`
  (`caches.py:669`) advises `clinvar citations --download --download-vcv-xml`, which still takes the monthly XML
  (`cli/clinvar_commands.py:255`). Late in a month the publish gate then refuses that result.
- **A stale comment.** `clinpgx.py:555-556` says "The direct lookup's sorted characters lose …". Since RM712,
  `_normalize_genotype` no longer sorts characters.

The same section also noted, outside this surface and already in 0.14.2, that at a deletion site the drafter writes
the reference homozygote in ClinPGx's unanchored spelling (`CTT/CTT`) but the heterozygote and `del/del` anchored, so a
hand-anchored `ATCT/ATCT` is reported unmatched (a warning, not a silent pass). It is left to the drafting surface and
is not part of this item.

**Evidence.** `probe_small.py` in the review's scratch folder (`data/interim/review/lanes/` in the `015-review`
worktree): `ClientAbsence(skip='bogus') -> pydantic_core._pydantic_core.ValidationError at record time, not at
construction`. The other three were read.

**What a fix would do.** `check_vocab` against `VALID_VERIFICATION_SKIPS` in `ClientAbsence.__post_init__`. Compare
`sha256_file` with the pin in `_snapshot_plan`. Have the standalone `--download-vcv-xml` default to
`_rebuild_vcv_source()`, or name `--vcv-xml-url` in the remedy. Correct the comment.

**Tests.** `ClientAbsence(skip="bogus")` refused at construction. A plan whose `LICENSE.txt` differs from its pin
refused. The remedy's text names a road the publish gate accepts.

## RM741 — the compiler checks no derived table against the module's species, so human rows written before the species was stated publish under a strict compile

**Severity** medium · **Status** open — **a minor, decided: 0.16** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** format (a coverage map keyed by the licence table's `source`, a new `VALID_WARNING_CODES` member) + compiler (the check) · *related* RM667, RM699, RM706, `@licensing-as-data`, `@warning-code-names-the-finding`, `@roster-is-as-wide-as-the-tables-it-reads`

**What happens.** A human-only pass writes gene-keyed rows while the spec still reads as human. The author then states
the animal's species and build. From then on every pass refuses before reading, so no tool re-derives or withdraws
those rows, and the compiler checks no derived table against the module's species. RM667's rule ("no pass writes human
facts into another species' module") is kept at write time and lost at publish time. RM699 closed this for
`resolution.csv` only, because that table carries `genome_build` and `usable_loci` filters on it; gene-keyed sidecars
carry no build (species reviewer, class 1, read at 0.15 `4cb0af04`). Already in 0.14.2. It is the ordinary path for a
first animal author: the scaffold writes `species: 9606` (`scaffold.py:177-179`), and RM706's refusal tells authors to
add `species: 9615`, which turns their earlier rows into a strict-valid dog artifact. No published module is non-human
today.

The class's small repair (the refusal names the pass's own file and its row count, and says to delete it) holds the
0.15 cut and is built there, with a known issue covering the rest. This item is the whole-class repair the pm placed in
0.16.

**Instances.** Run: `gene_metrics.csv` from `gene-metrics`. Read, not run: `dosage` (`gene_metrics.csv`,
`clingen.py:295`); `gene-validity` and `strchive-validity` (`gene_validity.csv`, `gene_validity.py:473`, `:522`);
`gwas` and `opentargets enrich` (`gwas_effects.csv`, `gwas.py:948`, `opentargets.py:704`); the attestation passes'
human checks in `verification.json` (`check-acmg`, `litvar coverage`, `alphagenome check`).

**Evidence.** In the review's scratch folder (`data/interim/review/species/` in the `015-review` worktree), copies made
by `mk_rsid.sh` and ending as `reference_examples/fgf5_dog_long_hair` plus one leftover file. Path A (scaffold state,
`species: 9606`, `GRCh38`): `gene-metrics --offline` gives `rows: 1 genes covered: 1 sources: ['gnomad']`. The author
states the dog; `gene-metrics` now refuses and does not mention the existing file. `compile dog_scaf dog_scaf_out
--strict` gives a digest, no error, and no warning about species or gene metrics. The output holds `manifest species
9615 ROS_Cfam_1.0` and `gene_metrics.parquet [('FGF5', 'ENSG00000138675', 'ENST00000312465', 'gnomad')]`. Path B (an
unrecognised build spelling `ros_cfam_1.0`, no species) ships the same row once the author follows the compiler's
advice.

**What a fix would do.** Record each human-only `source` as data in format, a coverage map keyed by the licence
table's `source` value. The compiler then warns on a derived table whose `sources.csv` row names a source that does not
cover the module's taxon. The warning is a new closed member of `VALID_WARNING_CODES`, an old-reader break listed in
0.16's upgrade note § 1, so the item is minor-sized.

**Tests.** A registry walk over `PASS_SPECIES`: for each human-only pass that writes, write its sidecar under 9606,
restate the species as 9615, and assert that the compile warns with the new code. An equality between the coverage
map's human-only sources and the sources those passes write.

## RM742 — eight species readers apply four rules to an unstated species, so an unrecognised build is read as human by the enricher and as unknown by the format

**Severity** medium · **Status** open — **a minor, decided: 0.16** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** format (one `spelling.module_taxon` helper) + enricher (`pass_species.require_species`) + compiler (`table_checks`, `variant_checks`) · *related* RM687, RM696, RM706, `@absent-is-not-different`, `@two-vocabularies-that-do-not-meet-withhold`

**What happens.** No shared "module taxon" helper exists. Each site resolves `species`/`genome_build` itself, and the
sites disagree on what an unstated species means (species reviewer, class 2, read at 0.15 `4cb0af04`):

| Site | Rule for an unstated species |
| --- | --- |
| `manifest.species_from_fields` (`manifest.py:2490-2511`), `_check_breed_on_human_module` (`table_checks.py:1373-1390`, RM687) | the stated taxon, else the build's, else unknown, withheld |
| `_check_contig_ploidy` (`variant_checks.py:359-361`, `:382`) | the stated taxon, else the build's, else human advice |
| `require_species` (`pass_species.py:166-189`) | refuses on a known non-human build, else runs as human, silently |
| `_check_population_without_ancestry` (`table_checks.py:1351-1353`), the `non_grch38_variant_keys` advice (`variant_checks.py:252`) | human whatever the build (the stated taxon only) |
| `validate.py:591`, `spec.py:1195`, `ensembl_species.py:101`, `species_placement.py:155` | their own `ASSEMBLIES.get` |

The gate also never compares a stated species with the build (`pass_species.py:170`, `:178`), while the compiler
refuses `species_disagrees_with_build` (`validate.py:626-633`). Running an unknown build as human is the decided rule
(ENRICHER.md "A missing, unknown or human build does not trigger this refusal", pinned by
`test_no_warning_off_a_known_animal_build`), because a 0.13 spec could name any free-text build such as `hg38`. The
defect is the silence: the compiler says "The format cannot verify the species for this build" for the same module
where the enricher writes human facts without a word. The population and restamp readers are already in 0.14.2; the
breed reader, a fourth rule, is new in 0.15.

This is a known issue in INTEGRATION_0_15 § 3: a misspelt build such as `canFam6` with no species still reads as human
in the enricher, and only the compiler's "unknown genome_build" warning says so.

**Evidence.** In the review's scratch folder (`data/interim/review/species/` in the `015-review` worktree).
`sweep.sh dog_unk` (`genome_build: ros_cfam_1.0`, no species, valid): no command refuses; `gene-metrics` writes human
FGF5 to `gene_metrics.csv`, `draft-repeats` writes 82 human STRchive loci as stubs, `check-acmg`, `litvar coverage`,
`alphagenome check` and `literature` write `verification.json`, and `enrich` writes `resolution.csv`. The spellings
`ros_cfam_1.0`, `canFam6` and `'ROS_Cfam_1.0 '` each write the human `FGF5,ENSG00000138675` row. `ptable.py` (one
`validate` per row): on `unstated, ROS_Cfam_1.0`, `population_without_ancestry` and the "Publish GRCh38 coordinates …
gnomAD" advice read human while ploidy gives the non-human advice, two species readings in one output; on `unstated,
ros_cfam_1.0` ploidy flips to human advice.

**What a fix would do.** One `spelling.module_taxon(species, genome_build) -> int | None` in format (stated, else
`ASSEMBLIES`, else `None`), called by all eight sites. On `None` a human-only pass warns once in the compiler's words
and keeps running; it refuses only when the stated taxon contradicts a known build. The two stated-only compiler checks
read the helper and withhold on `None`. No public surface moves.

**Tests.** An AST walk refusing a bare `ASSEMBLIES.get` outside the helper. The `ptable.py` rows as a parametrized
`validate` test asserting one species reading per module. A human-only pass on an unrecognised build warns once and
writes, and on a stated taxon contradicting a known build refuses.

## RM743 — the species registry walk finds passes by parameter names and a by-name special case, so public human-only functions stay invisible

**Severity** low · **Status** open — **a minor, decided: 0.16** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** enricher (`enricher/tests/test_pass_species.py::_called_passes`, `ipd_imgt_hla.check_module_names`, `ipd_imgt_hla.check_names`) · *related* RM702, RM715, RM706, `@registry-completeness`, `@roster-is-as-wide-as-the-tables-it-reads`

**What happens.** `_called_passes` (`enricher/tests/test_pass_species.py:566-614`, read at 0.15 `4cb0af04`) counts a
function as a pass only when a CLI command reaches it and it takes `spec` or `spec_dir`; or `_run_enrichment` calls it
directly and it has a parameter named exactly `client`; or it is `enrich_frequencies`'s private helper, followed by name
(`caller is enrich_frequencies`). RM702 and RM715 were two instances of this one class, found one at a time (species
reviewer, class 3). The roster mechanism is already in 0.14.2; 0.15 widened it by two special cases. The remaining
instance is real but nearly unreachable on a real module.

`ipd_imgt_hla.check_module_names(directory, *, offline, download)` (`ipd_imgt_hla.py:190-203`, reached from
`orchestration.py:3167`) and `check_names` (`:159-188`) have no gate. Their parameter is named `directory`, and they
take no `client`. `check_names` calls `ensure_ipd_imgt_hla_snapshot` (a fetch) when `download and not offline`.

**Evidence.** On `hla_dog` (`reference_examples/hla_alleles` restated as `species: 9615`, `ROS_Cfam_1.0`; scratch
folder `data/interim/review/species/` in the `015-review` worktree): `require_species(..., pass_name='enrich')`
refuses, while the direct `check_module_names(..., offline=True, download=False)` answers `3 assigned HLA allele
name(s) in ipd_imgt_hla_3.66.0: A*02:01, B*57:01, DRB1*15:01` from the human lane. Read and judged not instances:
`gene_validity.enrich_validity_assertions` (the caller injects the reader), `clinical.clin_sig_concordance` and
`concordance.write_concordance_tables` (rows and reference injected).

**What a fix would do.** Gate `check_module_names` and give it a `PASS_SPECIES` entry. Then derive the roster from
behaviour, not from names. No public surface moves.

**Tests.** An AST walk in which every public function that takes a module directory and reaches a human lane's
`ensure_*` or `resolve_*_reference`, or a client constructor, either calls `require_species` or is listed as exempt
with a reason. `check_module_names` on `hla_dog` refuses.

## RM744 — RM707's off-primary rule is the compiler's alone; the enricher's readers of `resolution.csv` still ask sources about alt-contig loci

**Severity** low · **Status** open — **a minor, decided: 0.16** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** enricher (`frequencies._alleles_from_resolution`, `assertions._alleles_from_resolution`, `gwas_sumstats._loci`, the `ld_pairs` back-fill) · *related* RM707, RM666, `@roster-is-as-wide-as-the-tables-it-reads`, `@resolution-reversible`

**What happens.** `usable_loci` (`compiler/.../resolution.py:787-806`, read at 0.15 `4cb0af04`) now skips GRCh38 alt,
patch and decoy rows. Several enricher passes read the same recorded rows with their own build-only filter, so they
still ask a source about an alt-contig locus and write a row for it (species reviewer, class 4):
`frequencies._alleles_from_resolution` (`frequencies.py:134-170`), `assertions._alleles_from_resolution`
(`assertions.py:120-140`), `gwas_sumstats._loci` (`gwas_sumstats.py:763-790`) and the `ld_pairs` back-fill
(`ld_pairs.py:545-560`). `litvar` (`litvar.py:709`) and `alphagenome_check` (`:288`) do go through `usable_loci`. It is
not silent: the compile warns and the weights are correct. The readers are already in 0.14.2; RM707 made the gap
visible by dropping the loci on the compiler side.

**Evidence.** In the review's scratch folder (`data/interim/review/species/` in the `015-review` worktree), `mo_alt` /
`mo_a`: `reference_examples/model_organisms` plus one `HSCHR3_4_CTG1` row for rs1801282, in the shape of RM707's real
rows. `freq_alt.py` with a recording gnomAD double shows `gnomAD asked: [..., 'HSCHR3_4_CTG1-1234567-C-G']`, and the
pass writes `HSCHR3_4_CTG1:1234567:C:G … not_found`. `assertions --offline` writes
`HSCHR3_4_CTG1:1234567:C:G,rs1801282,HSCHR3_4_CTG1,…` into `clinical_assertions.csv`. `compile` warns
`resolution.csv: ignored 1 locus row(s) off the GRCh38 primary assembly` and `frequencies.csv describes 1 coordinate(s)
no variant in this module sits at`, and still publishes the orphan row in `frequencies.parquet`. `offprimary_diff.py`:
the three predicates (compiler `resolution._off_primary`, enricher `outcome._off_primary`, the live parse at
`ensembl.py:845-848`) agree on every alt, patch and decoy name tried, and differ on purpose on another species'
chromosome names (`32`, `E1`, `F2`), which the compiler keeps so that RM666's wrong-build refusal fires.

**What a fix would do.** Make `usable_loci` the one placement reader for the enricher's position passes. It is already
public and already imported by `litvar` and `alphagenome_check`. No public surface moves.

**Tests.** An AST walk refusing a direct `row.chrom` read from a `ResolutionRow` list outside `usable_loci` in a pass
that asks a source. The `mo_alt` case: no source is asked about the alt-contig locus and no row is written for it.

## RM745 — RM700's reference-base check covers single-base substitutions only

**Severity** low · **Status** open — **a minor, decided: 0.16** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** enricher (`ensembl_species.py`, `species_placement._withheld_reason`) · *related* RM700, `@ref-mismatch-causes`, `@unreachable-not-absent`

**What happens.** `ensembl_species.py:385-399` (read at 0.15 `4cb0af04`) reads a base only when `vrs.is_substitution`
holds, and that is defined for one base only (`vrs.py:681-691`). An equal-length multi-base substitution is written
with no read of the reference (species reviewer, class 5). Separately, a placement that keeps one locus and withholds
another reports nothing about the withheld one, because `_withheld_reason` runs only when no locus survives
(`species_placement.py:305-320`); that half is read, not run. Introduced in 0.15, as a scope edge of RM700. Ensembl's
`allele_string` is the reference by construction (RM700's own note).

**Evidence.** `probe/test_probe_rm700_mnv.py` in the review's scratch folder (`data/interim/review/species/` in the
`015-review` worktree), on the test's own REST double: `GA/TC` gives `rows=[('32', 4533621, 'GA', 'TC', 'resolved')]
sequence_reads=[]`; `G/T` gives `sequence_reads=['/sequence/region/canis_lupus_familiaris/32:4533621..4533621:1']`.

**What a fix would do.** Read the span `pos..pos+len(ref)-1` for any equal-length REF and ALT. Count a partial
withholding in the pass's warning. No surface moves.

**Tests.** The `GA/TC` case reads the two-base span, and a mismatching base there withholds as the single-base case
does. A placement keeping one locus and withholding another counts the withheld one.

## RM746 — replaying RM680 from the artifact needs a hand-written cleanup step every consumer restates

**Severity** low · **Status** open — **a minor, decided: 0.16** (placed by the pm, 2026-12-26, 0.15 review round 1) · **Owner** format (`catalog_scores`, a helper beside `effective_terms`), docs (SCHEMAS.md's RM680 recipe) · *related* RM680, `@derived-not-stored`, `@resolution-reversible`

**What happens.** `effective_terms` takes `ModelTermRow`s. A `model_terms.parquet` row that resolution filled with
`ref` alone fails `ModelTermRow` validation ("state ref and alts together"). SCHEMAS.md's RM680 recipe tells each
consumer to clear that `ref` by reading `authored_ident`. That is a rule restated in every consumer, beside the
compiler's own (format reviewer, class C4, read at 0.15 `4cb0af04`). Introduced in 0.15 (new surface). It fails
loudly, never silently.

**Evidence.** In the review's scratch folder (`data/interim/review/format/` in the `015-review` worktree).
`rm680_e2e.py`, on `metaprs_cad_override`, whose rsID-only override is placed by resolution: without the step,
`ValidationError ... state ref and alts together`; with the documented step, `BoundScore.effective_signature`
(`sha256:a3498bee…`), the authored spec, the artifact parquets and the reversed spec all agree. `rm680_sig.py`, over
300 random scores: the new `fact_signature` over `RootModel(EffectiveTerm)` matches 0.14.2's pydantic-model bytes in
all 300, so published `effective_signature`s do not move.

**What a fix would do.** A format helper, for example `catalog_scores.override_rows(frame_rows)`, that applies the
`authored_ident` rule once. SCHEMAS.md's recipe then calls it. A new public function is additive.

**Tests.** `rm680_e2e.py`'s replay through the helper: the artifact's rows give the same `effective_signature` as the
authored spec and the manifest, with no hand step.

## RM747 — a recorded `authored_event` binds the authored contig, start and REF but not the ALT, so an ALT-only edit keeps a stale `same_event`

**Severity** medium · **Status** open — **a minor, decided: 0.15, the symbolic half; the insertion half 0.16** (sized by the pm, 2026-12-27, round 2's placement) (RM730's residual, the lead, 2026-12-27, from the RM730 build on `main`) · **Owner** format (`resolution.authored_coordinate_key`), compiler (`resolution` where it applies a verdict), enricher (`events`, where it writes `judged_coordinate`) · *related* RM730, RM375, `@a-recorded-judgement-is-a-fact`, `@symbolic-alleles`

**What happens.** RM375 binds a recorded `authored_event` verdict to the coordinate it judged:
`judged_coordinate = authored_coordinate_key(chrom, start, ref)`, recomputed by the compiler from the row it would apply
the verdict to. The ALT is not part of it. Since RM730 a symbolic `<DEL:n>` reads `same_event` when its length matches the
table's spelled-out deletion, and its REF is only the one anchor base. An author who then edits only the length
(`<DEL:926>` to `<DEL:500>`) keeps the old `same_event` until `enrich --rederive`, and `strict` passes the row on a verdict
about another event. The RM730 build confirmed this by running it. The same gap reaches a spelled-out insertion, whose
REF is also the anchor alone (`A>AT` edited to `A>ATT`): read, not run.

**What a fix would do.** Bind the verdict to the ALT where the REF does not carry the event's extent (a symbolic allele's
length, an insertion's inserted bases), on both sides through the one helper, so the two tiers cannot spell it two ways.
Before RM730 every symbolic-deletion verdict was `undecided` and refused under `strict`, so re-keying those rows loses
nothing; a spelled-out insertion's recorded verdict would need a rederive once. The helper's signature is public
(`just_dna_format.resolution`), which sizes the change.

**Tests.** The RM730 fixture with its length edited after `enrich`: `strict` refuses until rederived. The same for an
insertion's ALT edit. A row whose ALT did not change keeps its verdict.

**Sized, the pm, 2026-12-27 (0.15's round 2):** the symbolic half into 0.15, since RM730 made it reachable: after an edit to a `<DEL:n>` length alone, `strict` passes the row on a verdict about another event. The key carries the ALT for a symbolic allele, through an optional argument of `authored_coordinate_key`. The insertion half is 0.16: re-keying it in place would make `strict` refuse a valid module until it is enriched again, so the compiler must go on accepting the old key where no ALT was recorded.

**Built, the symbolic half (2026-12-27, on the `0.15` branch, 81cd2912).** `authored_coordinate_key` takes an optional `alts`; when any member is symbolic the key carries the whole ALT list, each member keyed and the list sorted (D5), so a reordered list is the same claim. The enricher's `authored_event` and the compiler's `recorded_verdicts` pass the row's `alts` through that one helper; spelled alleles and every three-argument call keep their key byte for byte. A `resolution.csv` written by 0.14.4 reads as never judged for a symbolic row, so strict refuses it and names `enrich --rederive` (no compatibility path, the pm, 655393016). One departure from the Tests paragraph: after a rederive, a `<DEL:500>` edited against the real 926-base deletion stays `undecided` and strict still refuses, as RM730 decides; strict passes once the rsID's own deletion is 500 bases (tested on a stand-in snapshot). `ResolutionRow.judged_coordinate`'s description names the new key (c71c0f52).

**Still open:** the insertion half (a spelled-out insertion's ALT, `A>AT` to `A>ATT`), placed in 0.16 by the pm.

## RM748 — `spec_tables` still hashes an unreadable `module_spec.yaml` under GRCh38 while `content_signature` now refuses it

**Severity** low · **Status** open — **a minor, decided: 0.16** (sized by the pm, 2026-12-27, round 2's placement) (the lead, 2026-12-27, a residual of 0.15's review-round-1 build B1-b) · **Owner** compiler (`load.spec_tables`, `load._tables_for_config`) · *related* RM693, RM664, RM652

**What happens.** B1-b (0.15, 8bb94569) made `content_signature(spec_dir)` load `module_spec.yaml` through
`load_spec`, so a missing, non-UTF-8, malformed or invalid spec raises `SpecError`. `spec_tables(spec_dir)`, the
public function documented as returning "the parsed, defaults-folded authored rows `content_signature` hashes, and the
declared build", still calls `_tables_for_config(..., config=None)`, which loads the yaml with `_load_yaml`, drops its
errors, and falls back to `DEFAULT_GENOME_BUILD` (the comment there says so: "A spec whose yaml will not load falls
back to the format default"). On one broken spec the two public readers now disagree: one raises, the other returns
rows stamped for GRCh38 and no defaults fold, so a per-row diff tool built on `spec_tables` (S53) compares rows the
signature would never hash.

**Proposed.** `spec_tables` loads through `load_spec` as `content_signature` does and raises the same `SpecError`;
the fallback comment goes. A public function that returned now raises on that input, so this is minor-class. The
build's report (`015-r1b`) reproduced it separately and left it out of the authorized repair.

**Sized, the pm, 2026-12-27 (0.15's round 2):** 0.16, since a public function that begins to raise should land after the consumers' preview; a known issue in INTEGRATION_0_15 § 3 meanwhile.

**Residuals** none yet.

## RM749 — a lane override starting with `~/` is expanded by `cache status` but read literally by every resolver

**Severity** low · **Status** open — **a patch, decided: the patch after 0.15.0** (sized by the pm, 2026-12-27, round 2's placement) (the lead, 2026-12-27, a residual of 0.15's review-round-1 build L1) · **Owner** enricher (`locations._parquet_cache_place`, `locations._resolve_parquet_cache`, `caches._ladder_dir`) · *related* RM710, RM443

**What happens.** `caches._ladder_dir`, which `cache status` reads, returns `Path(override).expanduser()` for a
lane variable (`JUST_DNA_ENSEMBL_RSID_INDEX_CACHE=~/caches/idx`, say). The resolvers' ladder,
`locations._parquet_cache_place` and `_resolve_parquet_cache`, returns `Path(candidate)` with no expansion, so the
same value names `./~/caches/idx` relative to the working directory. `cache status` then reports a lane present that
`enrich` and `lookup_loci` do not find, and they scan or refuse instead: two readers of one variable giving two
answers (the shape RM710 closed for `.env`). The base variable goes through `_cache_dir`; whether it expands is to be
checked in the same fix.

**Proposed.** One expansion rule for every reader of a cache variable, at the one place the value is read
(`_cache_value` or the ladder helper), with a test that sets a `~/` override and asserts `cache status`, the
resolver and the rebuild notice name one directory. No public name moves.

**Sized, the pm, 2026-12-27 (0.15's round 2):** the patch after 0.15.0, with the `mypy-protobuf` build-requirement pin beside `grpcio-tools`.

**Residuals** none yet.

## RM750 — the `phase` and `identical` ambiguity warnings say "different conclusions" and "the rows disagree" for a group joined only by a context one pair omits

**Severity** low · **Status** open — **a minor, decided: 0.16** (sized by the pm, 2026-12-27, round 2's placement) (the lead, 2026-12-27, a residual of 0.15's review-round-1 build B1-a) · **Owner** compiler (`table_checks`, the two warnings at `table_checks.py:897` and `:910` on 0.15) · *related* RM708, RM266, `@warning-text-is-api`, `@the-signal-may-already-be-firing-with-the-wrong-words`

**What happens.** Since B1-a (0.15, 2bc64270) a `phase` or `identical` group also forms when one pair states a
trait, drug or clinical context the other leaves out: the silent pair's call there is unknown, so the group is listed.
The warnings' words still describe only the old case: the `phase` one says "same unphased genotype, different
conclusions" and the `identical` one "the rows disagree, so at most one can" be right. For a group whose pairs agree
everywhere they both speak, neither is true: nothing conflicts, one pair is silent. The build kept the established
wording on purpose; warning text is pinned API, so changing it is a decision.

**Proposed.** Words that cover both readings (the rows differ, or one pair says nothing where the other does), pinned
in `emitted_texts`, with the COMPILER warning catalogue updated; or a second count in the same warning naming the
silent-context groups apart. Either moves a pinned phrase, so minor-class; the pm places it, 0.15 or later.

**Sized, the pm, 2026-12-27 (0.15's round 2):** 0.16, since it moves a pinned phrase; a known issue in INTEGRATION_0_15 § 3 meanwhile.

**Residuals** none yet.

## RM751 — `sv_extents.csv` describes `variants.csv` rows only: CYP2D6's `*5` deletion in `haplotypes.csv` and RM65's copy-number rows have no extent

**Severity** low · **Status** open — **a minor, proposed** (the lead, 2026-12-27, RM688's residual (1), filed at the 0.15.0 cut) · **Owner** format (`sv_extents`), compiler (`sv_extent_checks`) · *related* RM688, RM65, RM5, `@symbolic-alleles`

**What happens.** RM688 (0.15) lets an author state how exactly a symbolic allele's breakpoints are known, in
`sv_extents.csv`, and `sv_call_verdict` matches a sample's structural call against it. The table describes
`variants.csv` rows only (`sv_extent_checks.described_variants`). A symbolic allele in `haplotypes.csv`, such as
CYP2D6's `*5` whole-gene deletion, and RM65's copy-number rows cannot carry an extent, so a consumer matching a called
deletion against a star allele's definition has no tolerance to read. PROPOSAL_0_14_PT2 § 9 lets them join under the
same key later.

**What a fix would do.** Extend the rows an extent may describe to `haplotypes.csv` (and, if the measurement supports
it, copy-number rows), with the same duplicate-key and start-range checks. An optional reach of an existing table:
minor-legal, for the pm to size.

**Residuals** none yet.

## RM752 — `sv_extents`' duplication, inversion and insertion thresholds are unmeasured, and its tests use one ClinVar deletion rather than the seven § 9 measured

**Severity** low · **Status** open — **a minor, proposed** (the lead, 2026-12-27, RM688's residuals (2) and (3), filed at the 0.15.0 cut) · **Owner** format (`sv_extents` defaults and their tests) · *related* RM688, `@probe-the-real-file`

**What happens.** RM688's default thresholds were measured for deletions only (`SV_OVERLAP_MATCH` 0.7, `SV_OVERLAP_UNKNOWN`
0.5). Duplications and inversions take the deletion thresholds unmeasured, and insertions take truvari's 500 bases and
0.7 size similarity (`SV_INSERTION_START_DISTANCE`, `SV_INSERTION_SIZE_SIMILARITY`), also unmeasured here. The seven
deletions PROPOSAL_0_14_PT2 § 9 measured on are not in the repository, so the tests use ClinVar's 926 bp MSH2 deletion
(rs1667266283) as the row with calls placed around it, not those extents.

**What a fix would do.** One measurement round per event kind on real calls (as § 9 did for deletions), the thresholds
moved only where the measurement says so, and the measured extents brought into `assets/` as fixtures where their
terms allow. A threshold move changes verdicts, so minor-class; the pm sizes it.

**Residuals** none yet.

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
