# Agent Guidelines — just-dna-format

This repo is a **uv workspace** publishing three libraries in dependency tiers
(`enricher → compiler → format`):

- **`just-dna-format`** — the schema contract: pydantic models for the authored spec DSL and the
  compiled `manifest.json`, plus integrity/identity helpers. `pydantic` + `cryptography` only (the
  latter solely for Ed25519 signing), so any verify-only consumer stays light. → [docs/SCHEMAS.md](docs/SCHEMAS.md)
- **`just-dna-compiler`** — the reference compiler: a validated spec → a multi-parquet artifact +
  manifest (the three-parquet SNP core plus one parquet per optional table kind). `polars`/`pyyaml`/
  `typer` — **pure-Python and duckdb-free since 0.5**. → [docs/COMPILER.md](docs/COMPILER.md)
- **`just-dna-enricher`** — the network tier, the **only** package that fetches: it *produces* the
  injected `resolution.csv` the compiler consumes (cache → HF snapshot → live Ensembl V2/V1) and
  carries the module-upload publisher surface. `httpx`/`tenacity`/`huggingface-hub`. → [docs/ENRICHER.md](docs/ENRICHER.md)

Any consumer picks the tier it needs. **`just-dna-format` and `just-dna-compiler` never fetch**
(Principle 2 — inject-only); all network + HuggingFace live in `just-dna-enricher`. There is still
**no app and no orchestration here** — those live in `just-dna-pipelines` / `just-dna-lite` /
`just-dna-marketplace`.

**This file is headlines only.** Every rule below is one or two lines; the reasoning behind it — what
broke, what was measured, which repair was refused — lives in
**[docs/AGENT_NOTES.md](docs/AGENT_NOTES.md)**, section by section, and in the per-tier docs. When you
add a hard-won lesson, put the narrative there and one line here. Do not grow this file back into the
gotcha book: it is loaded into every session and has a size ceiling.

## The doc map — what each answers, and what to grep

**`docs/` root holds only what is still live.** Five subfolders hold the rest, and nothing in them is
edited as routine work (a sixth, `docs/seats/`, is live: the seats' primings and notes, in the table below):

- **`docs/history/`** — the closed record: the retired halves of the three history files, the round-2
  consumer thread, `ROADMAP_0_7.md`, `ROADMAP_0_8.md`, `ROADMAP_0_9.md`, `ROADMAP_0_10.md`, `ROADMAP_0_11.md`, `ROADMAP_0_12.md`, `ROADMAP_0_13.md`, `ROADMAP_0_14.md`, `ROADMAP_0_15.md` and `ROADMAP_0_16.md`, and the superseded upgrade notes
  (`INTEGRATION_0_6.md`, `INTEGRATION_0_7.md`, `INTEGRATION_0_8.md`, `INTEGRATION_0_9.md`, `INTEGRATION_0_10.md`, `INTEGRATION_0_11.md`, `INTEGRATION_0_12.md`, `INTEGRATION_0_13.md`, `INTEGRATION_0_14.md`, `INTEGRATION_0_15.md`). **Count the halves from `ls`, never from a sentence here** —
  each has been split more than once, at the release boundary of the day.
- **`docs/proposals/`** — the `PROPOSAL_*` design threads, **all concluded; `PROPOSAL_0_14_PT2` § 9
  (RM688) stays in force until 0.15 ships it** (count from `ls`). A live one wins over the
  roadmap files until its items land; a closed one is closed against reopening its own decisions, never
  against recording a new one taken inside the same release. **Read a proposal beside
  its items' ROADMAP_HISTORY entries, never alone** — entries there say things their own probe or
  build later refuted, so an unprobed entry is a question and a probed one is still only a proposal.
  An item still open is tracked in ROADMAP like any other open item, never by the proposal. A dated
  addendum is where a departure from a build order is recorded rather than contradicted silently.
- **`docs/probes/`** — the measured rounds, one topic each: `CIVIC_IDENTITY_PROTOCOL` (resolving a
  variant a source names but does not identify) with its source-agnostic handout
  `IDENTITY_FROM_A_NAME` and `CIVIC_LEGACY_INSERTIONS`; `rm170_kleene` (RM170's design record — the
  advocacy the shipped check follows, and the two repairs it refuses); `CONTRADICTION_CORPORA`
  (**read before designing anything that reads a source disagreeing with itself**); `MITOMAP_STATUS`
  (its `status` column is a **two-token grammar**); `rm171_diff_strategy` (**read before touching the
  MITOMAP lanes** — the increment against ClinVar, never the photocopies, why APOGEE's `VUS+`/`VUS-` are withheld, and why `VUS*` is a VUS since 0.15);
  `CLINPGX_ARCHIVES` (**a retired filename still answers 200**, so the builder refuses the old member
  names); `ALPHAGENOME_ATLAS` (the bulk artifacts are **not one licence** — of the three it probed only the
  AVI scores are commercially usable, and the page has listed more of both kinds since; §2.6 names the four things the Terms need that `SourceRow` cannot say);
  `GENOMI_SURVEY` (the competitor read of genomi — a *runtime*, not a format; its thirteen-record
  curated catalogue is a `variants.csv` in Python, §7 is a **run** compile refusal rather than a sketch,
  and §8 ranks the seven real annotation gaps, all priced as derived sidecars); `CLAWBIO_SURVEY`
  (the other half of RM188 — 97 agent skills, **68 `planned`**, whose four inlined variant tables
  are a module in a shape nothing validates; its five gaps are `consequence`/`impact`, a
  region-keyed dosage row, a per-tissue eQTL, a fine-mapping posterior, and **warfarin as RM28's
  second corpus entry**); `GKS_SURVEY` (the GA4GH GKM family against our tables — **our
  per-genotype grain has no GKS counterpart**, a Cat-VRS id is publisher-assigned rather than a digest,
  VRS 2.1 re-ids ambiguous insertions while vrs-python still mints 2.0.x, and ClinVar-GKM's CC0
  `allele.parquet` is an offline placement check) with its companion `METAKB_VARNORM_SURVEY`
  (variation-normalizer mints our ids byte for byte and refuses the names our identity protocol exists
  for; metakb has no public v2 API and turns CIViC's `NOT KIT D816V` into a positive claim); and the
  dogfood and VCF audit rounds. **No `RMn` is filed there.**
- **`docs/audit/`** — the tier references re-derived from the code, **evidence, never contract**; the
  maintained reference is the one in `docs/` root.
- **`docs/vendor/`** — upstream files kept for reference; **count them from `ls`, never from a
  sentence here**.

| Doc | Answers | Grep for |
| --- | --- | --- |
| [CONSTITUTION.md](docs/CONSTITUTION.md) | the 9 principles + goals/non-goals. Wins over any plan. **Rules only** — no reasoning lives there | `grep -n '^[0-9]\+\. \*\*' docs/CONSTITUTION.md` |
| [CONSTITUTION_AMENDMENTS_HISTORY.md](docs/CONSTITUTION_AMENDMENTS_HISTORY.md) | *why* each amendment was made — the reasoning the charter bans from itself | `grep -n '^## ' docs/CONSTITUTION_AMENDMENTS_HISTORY.md` |
| [BLIND_REDERIVATION.md](docs/BLIND_REDERIVATION.md) | the **method** behind `docs/audit/` — derive a surface twice, top-down from the release and bottom-up from the code with the reference unread, and reconcile. The contradictions are the deliverable; run it before a cut | `grep -n '^## ' docs/BLIND_REDERIVATION.md` |
| [AGENT_NOTES.md](docs/AGENT_NOTES.md) | the long-form gotcha book behind this file | `grep -n '^## ' docs/AGENT_NOTES.md`, then the symbol name |
| [RM_TOC.md](docs/RM_TOC.md) | where any `RMn` lives, status included — the complete list, **paged by number** (`RM_TOC_000_099.md`, …) behind one entry page that holds the reservations. **Claim a new number with the seats kit's `item-next.py`** (`sh "$BLUEPRINTS_KIT/bin/py.sh" "$BLUEPRINTS_KIT/classes/triage/item-next.py" --note "…"`: scan + locked reservation, its paths from `.blueprints.toml` `[triage]`), never by reading the highest off the file — an index is not an allocator, and two sessions once filed the same RM159; `.claude/file-item.py` claims it and files the entry and its row whole | `grep -n 'RM47' docs/RM_TOC*.md` |
| [ROADMAP.md](docs/ROADMAP.md) | open items, the idea-book, and **three** trackers: reserved-namespace, 1.0-cleanup, and the **parking-condition gate audit** (a deferral's gate is dishonest when nothing can satisfy it until the item ships — check a new parked item against it at filing) | `grep -n '^## RM' docs/ROADMAP.md` |
| [ROADMAP_HISTORY.md](docs/ROADMAP_HISTORY.md) | shipped items with their rationale, **0.7 onward**. The 0.6 line is in [history/](docs/history/ROADMAP_HISTORY_0_6.md) and pre-0.6 in [history/](docs/history/ROADMAP_HISTORY_PRE_0_6.md) — three halves now, so **use RM_TOC rather than guessing one**. The boundary is a **tag** read off `git show v0.6.6:`, never a date: three rounds dated 2026-08-21 shipped in 0.7.0 | `grep -rn '^## RM' docs/ROADMAP_HISTORY.md docs/history/` |
| [ROADMAP_0_17.md](docs/ROADMAP_0_17.md) / [ROADMAP_1_0.md](docs/ROADMAP_1_0.md) | the open minors' **scope** (0.17's items, then the methylation minor under its own heading) and, in 1_0, the deferred items, each with its reason. **The minor file is named for the release that will decide its contents**, so a cut closes one and opens the next — 0_7 closed on 2026-08-31, 0_8 at the 0.8.0 cut on 2026-11-05 and 0_9 (0.9's scope, its trial rules, review sortings and rescope) at the 0.9.0 cut on 2026-11-26 and 0_10 (0.10's scope, its preview and both review rounds' placements) at the 0.10.0 cut on 2026-11-28 and 0_11 (0.11's scope and the items that joined it) at the 0.11.0 cut on 2026-12-10 and 0_12 (0.12's scope, the items that joined it and both review rounds' placements) at the 0.12.0 cut on 2026-12-16 and 0_13 (0.13's scope and both review rounds' placements) at the 0.13.0 cut on 2026-12-23 and 0_14 (0.14's scope and its review round's placements) at the 0.14.0 cut on 2026-12-25 and 0_15 (0.15's scope, its preview and both review rounds' placements) at the 0.15.0 cut on 2026-12-27 and 0_16 (0.16's scope, its preview and both review rounds' placements) at the 0.16.0 cut on 2027-01-01, all into [history/](docs/history/ROADMAP_0_16.md) | `grep -n '^## RM' docs/ROADMAP_0_16.md docs/ROADMAP_1_0.md` |
| [CHANGELOG.md](docs/CHANGELOG.md) | what shipped, newest first (shared across the ecosystem repos); **the 0.7 line onward**, with the 0.6 entries in [history/](docs/history/CHANGELOG_0_6.md) and pre-0.6 in [history/](docs/history/CHANGELOG_PRE_0_6.md). Both cuts are at a **tag**, never a date — grep across all three halves | `grep -rn '^## 2026-' docs/CHANGELOG.md docs/history/` |
| [INTEGRATION_0_6.md](docs/history/INTEGRATION_0_6.md) | the 0.5.4→0.6 surface delta and the per-consumer check/change lists. **Archived to `docs/history/` at the 0.7.0 cut** — a superseded upgrade note is a closed record, and the live one is INTEGRATION_0_16 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_6.md` |
| [INTEGRATION_0_7.md](docs/history/INTEGRATION_0_7.md) | the 0.6.6→0.7 surface delta, the same shape one release on — and the one **old-reader break** (`VerificationRecord.producer` vs `extra="forbid"`). **Archived to `docs/history/` at the 0.8.0 cut**, as 0_6 was at 0.7.0 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_7.md` |
| [INTEGRATION_0_8.md](docs/history/INTEGRATION_0_8.md) | the 0.7→0.8 surface delta, the 0.8 line's patches through 0.8.10 and the known issues they fixed. **Archived to `docs/history/` at the 0.9.0 cut**, as 0_7 was at 0.8.0 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_8.md` |
| [INTEGRATION_0_9.md](docs/history/INTEGRATION_0_9.md) | the 0.8.10→0.9 surface delta (no old-reader break: the compiler did not move) and the known issues 0.9 shipped with. **Archived to `docs/history/` at the 0.10.0 cut**, as 0_8 was at 0.9.0 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_9.md` |
| [INTEGRATION_0_10.md](docs/history/INTEGRATION_0_10.md) | the 0.9.0→0.10 surface delta, its old-reader breaks (eight new closed members, plus new `extra="forbid"` fields) and the known issues 0.10 shipped with. **Archived to `docs/history/` at the 0.11.0 cut**, as 0_9 was at 0.10.0 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_10.md` |
| [INTEGRATION_0_11.md](docs/history/INTEGRATION_0_11.md) | the 0.10.0→0.11 surface delta, its old-reader breaks (one new closed member, the warning code `rsid_ambiguous_one_variant`; two new optional fields on `extra="forbid"` models) and the known issues 0.11 shipped with. **Archived to `docs/history/` at the 0.12.0 cut**, as 0_10 was at 0.11.0 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_11.md` |
| [INTEGRATION_0_12.md](docs/history/INTEGRATION_0_12.md) | the 0.11.0→0.12 surface delta, its old-reader breaks and the known issues 0.12 shipped with. **Archived to `docs/history/` at the 0.13.0 cut**, as 0_11 was at 0.12.0 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_12.md` |
| [INTEGRATION_0_13.md](docs/history/INTEGRATION_0_13.md) | the 0.12→0.13 surface delta (with 0.13.1, its first patch), its old-reader breaks, what changed since the preview and the known issues 0.13 shipped with. **Archived to `docs/history/` at the 0.14.0 cut**, as 0_12 was at 0.13.0 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_13.md` |
| [INTEGRATION_0_14.md](docs/history/INTEGRATION_0_14.md) | the 0.13→0.14 surface delta (with 0.14.1 to 0.14.4, its patches, at the end of § 1), its old-reader breaks, the species block a consumer reads through `module_species`, what changed since the preview and the known issues 0.14 shipped with. **Archived to `docs/history/` at the 0.15.0 cut**, as 0_13 was at 0.14.0 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_14.md` |
| [INTEGRATION_0_15.md](docs/history/INTEGRATION_0_15.md) | the 0.14→0.15 surface delta (with 0.15.1 to 0.15.3, its patches), its old-reader breaks, the behaviour changes and corrected derivations, what changed since the preview and the known issues 0.15 shipped with. **Archived to `docs/history/` at the 0.16.0 cut**, as 0_14 was at 0.15.0 | `grep -n '^## \|^### ' docs/history/INTEGRATION_0_15.md` |
| [INTEGRATION_0_16.md](docs/INTEGRATION_0_16.md) | **the live upgrade note**: the 0.15→0.16 surface delta, its **old-reader breaks** (§ 1's table is the checked list of every new closed member), the new public names and fields, the behaviour changes and corrected derivations, the per-consumer lists, the **known issues** 0.16 ships with (§ 3) and what changed since the preview (§ 4) | `grep -n '^## \|^### ' docs/INTEGRATION_0_16.md` |
| [index.md](docs/index.md), [GETTING_STARTED.md](docs/GETTING_STARTED.md), [CONSUMING.md](docs/CONSUMING.md), [COMPILING.md](docs/COMPILING.md), [ENRICHING.md](docs/ENRICHING.md) | the **user-facing** front of the docs site: a landing page and one task guide per audience (consumer / compiler operator / enricher operator), sitting *in front of* the tier references and citing them. Every command in them was run before it was written. They add no rule — a rule they seem to state lives in the reference, and the guide is wrong if the two differ | `grep -rn '^## ' docs/GETTING_STARTED.md docs/CONSUMING.md docs/COMPILING.md docs/ENRICHING.md` |
| [TABLES.md](docs/TABLES.md) | the **hand-written half** of the per-table reference — one `## <name>.csv` section per table: the grain of a row, which cells a person decides, why the artifact has its shape, the symptom when it is wrong. **A build input, not a page**: sections are spliced above the *generated* columns on each table's site page, so never restate a column here. Required for every lead table, optional for the rest, asserted asymmetrically | `grep -n '^## ' docs/TABLES.md` |
| [SCHEMAS.md](docs/SCHEMAS.md) | models, CSV families, conventions, the hash family (one signature per derived sidecar, plus the two identity halves and the three verification ones — the roster states the rule, never a total), the tri-state inventory, the allele grammar | `grep -n '^## ' docs/SCHEMAS.md` |
| [COMPILER.md](docs/COMPILER.md) | validation ceiling, compile pipeline, **§ Resolution** + round-trip matrix, reverse, coverage, **deterministic ordering**, the **warning-text catalogue** a consumer greps | `grep -n '^## ' docs/COMPILER.md` |
| [ENRICHER.md](docs/ENRICHER.md) | resolver chain, the check table, rate limits, caches, publish/upload, and the open questions the code does not answer | `grep -n '^## ' docs/ENRICHER.md` |
| [DRAFTING_MATURITY.md](docs/DRAFTING_MATURITY.md) | the post-RM228 read on drafting as a **mechanism**: the four patterns the seven providers taught (a copy drifts toward its author's mental model; the correct-looking implementation is where the subtle bug lives; a justification narrower than its scope becomes a blind spot; an import cycle is a diagnosis) and the six things still missing, largest first — **no common `DraftResult` protocol, so `covered` is still hand-written seven times**. Read before adding a provider or unifying one | `grep -n '^## ' docs/DRAFTING_MATURITY.md` |
| [CACHE_SURFACE.md](docs/CACHE_SURFACE.md) | what a `CACHE_LANES` entry is, the three stages and the reason an absent one must state, and **a checklist for adding a lane where every line names the test that asserts it**. Written after a lane shipped with a `publish_repo` no command could reach (RM202) | `grep -n '^- \[ \]' docs/CACHE_SURFACE.md` |
| [MODULE_LIFECYCLE.md](docs/MODULE_LIFECYCLE.md) | origin → publish → a consumer's join; **what pass 2+ moves** | `grep -n '^## ' docs/MODULE_LIFECYCLE.md` |
| [FAQ.md](docs/FAQ.md) | settled questions keyed by *question* ("why did my digest move?") | `grep -n '^\*\*' docs/FAQ.md` |
| [RELEASE_CYCLE.md](docs/RELEASE_CYCLE.md) | how an `RMn` becomes a release: the seats, **version by omission** (non-blocked patch items go into the next patch on `main` unasked; an undecided part gets an interview first; **a commit on `main` is patch scope only** — minor-class work goes on the open minor branch; `0.16` is open since 2026-12-29), the minor cycle from interview to cut (a review reports **error classes**, never single instances; a docs pass re-runs the user guides before the cut), and tic/tac **in force from 0.9**: even minors carry features and the maintainer's decisions, odd minors fixes and decided work, a fix minor started at 10–20 items. The §4 item counts are otherwise a lamp, never a start pistol | `grep -n '^## ' docs/RELEASE_CYCLE.md` |
| [DECISIONS.md](docs/DECISIONS.md) | the maintainer's calls, one `## Dn` entry each, newest last: what was decided, their words, why, the alternative rejected. Never edited after the fact; a later call names the one it amends. The seat a decision was given to writes it (the seats kit's base, D267) | `grep -n '^## D' docs/DECISIONS.md` |
| [seats/README.md](docs/seats/README.md) | the three seats a session takes with `/seats:seat` (lead, pm, correspondence): each one's priming, notes, inbox and what it owns. Who sizes a scope (pm) and who executes it (lead) | `grep -n '^| \*\*' docs/seats/README.md` |
| [CONSUMER_SUGGESTIONS.md](docs/CONSUMER_SUGGESTIONS.md) | the **open** consumer inbox (`Sn`) — empty means nothing owed | `grep -n '^## S' docs/CONSUMER_SUGGESTIONS.md` |
| [CONSUMER_SUGGESTIONS_HISTORY.md](docs/CONSUMER_SUGGESTIONS_HISTORY.md) | answered `Sn`, verbatim, with the reply; it keeps the **whole** contents list across all three halves. **S62 onward live here**; the 0.6 line's S25–S61 sit in [history/](docs/history/CONSUMER_SUGGESTIONS_HISTORY_0_6.md) and 0.5's S1–S24, S27, S28 in [history/](docs/history/CONSUMER_SUGGESTIONS_HISTORY_PRE_0_6.md) | `grep -rn '^## S[0-9]' docs/CONSUMER_SUGGESTIONS_HISTORY.md docs/history/` |
| [CONSUMER_TRIAGE_LOOP.md](docs/CONSUMER_TRIAGE_LOOP.md) | the runbook for answering an `Sn`, and the ledger | `grep -n '^## ' docs/CONSUMER_TRIAGE_LOOP.md` |
| [USE_CASES.md](docs/USE_CASES.md) | a use case → enabled / consumer-side / gap. **Start a design task here** | `grep -n '^## ' docs/USE_CASES.md` |
| [REFERENCE_EXAMPLES.md](docs/REFERENCE_EXAMPLES.md) | how to author each case with today's bricks; indexes `reference_examples/` | `grep -n '^## ' docs/REFERENCE_EXAMPLES.md` |
| [PUBMIND_ASSESSMENT.md](docs/PUBMIND_ASSESSMENT.md) | the 2026-08-28 assessment of PubMind — what it competes with (little), what it complements (a lot, upstream), what its open channel actually contains, and the four-section adoption design behind RM134: a ClinVar-shaped derived snapshot, a three-way ClinVar concordance check, drafting, and the hint | `grep -n '^## ' docs/PUBMIND_ASSESSMENT.md` |
| `docs/proposals/PROPOSAL_*.md` — **enumerate with `ls`**, a hand-kept list here goes stale | design threads with their charter checks and open questions. **0.6 and 0.8 have two each and 0.7 has four** — a `PT2`, `PT3`, `PT4` sort the items that landed behind each preceding round, so the count grows within a release and the sentence stating it goes stale; `ls` is the answer, as the first column already says. They are records, not plans; how to read one is the `docs/proposals/` bullet above | `grep -n '^## ' docs/proposals/PROPOSAL_0_7_PT2.md` |
| [DOGFOOD_0_6.md](docs/probes/DOGFOOD_0_6.md), [DOGFOOD_0_6_FINDINGS.md](docs/probes/DOGFOOD_0_6_FINDINGS.md), [VCF_4_4_AUDIT.md](docs/probes/VCF_4_4_AUDIT.md) | probe rounds and what they broke | `grep -n '^## ' docs/probes/DOGFOOD_0_6_FINDINGS.md` |
| [audit/](docs/audit/README.md) | the **2026-09-11** code-first re-derivation of all three tier references (the 2026-08-18 round is at `0e5fc58^`), and the instrument that found RM93–RM100 and then RM207–RM209. Its durable material is **merged**; what stays there is dated detail (per-parquet columns, per-command flags) that would rot in a maintained doc. Never edit one to record a fact | `grep -rn '<symbol>' docs/audit/` |

Cross-cutting greps worth knowing: an `RMn` or `Sn` anywhere → `grep -rn 'RM47' docs/`; a symbol's
rule → `grep -rn 'hosting_verdict' docs/ schema/ compiler/ enricher/`; a warning a consumer quoted →
`grep -rn 'have no chrom+start' compiler/ docs/`.

## Read these first, in this order

1. **[docs/CONSTITUTION.md](docs/CONSTITUTION.md) — the durable charter. READ IT BEFORE JUDGING OR
   CHANGING ANYTHING.** Declarative-not-code, no network, backward-compat within a major,
   integrity-as-identity, orthogonal axes, the vocabulary idiom, round-trip/idempotency, requiredness
   compatibility, release-class-is-not-staleness, and what a change costs by layer. When a plan
   conflicts with it, it wins; **an audit that has not read it is incomplete**, since P3/P7/P8 decide
   whether a change is even legal. It is **self-contained** — it names no other document, and the
   navigation into the living material is here. Never add an outward pointer to it.

   **It is rules only, by its own header item**: no reasoning, evidence, open questions, superseded
   states or rhetoric, and no outward reference beyond a published version a rule turns on. When you
   amend it, the *rule* goes there and the *why* goes in
   [CONSTITUTION_AMENDMENTS_HISTORY.md](docs/CONSTITUTION_AMENDMENTS_HISTORY.md) — which may cite `RMn`
   and consumer reports freely. That split is what keeps a file read in full from growing.

   **Never delegate a Constitution question to a spawned agent — read it yourself, in full.** A
   summary of a charter drops the qualifier the decision turned on ("additive" vs "non-breaking",
   `None` vs `False`, "tightened" vs "loosened"). Same for any durable rule you are about to *judge* a
   design against, and for the exact test that pins a behaviour. Delegation is for **finding**, never
   for **deciding**.
2. **[docs/ROADMAP.md](docs/ROADMAP.md)** — open items only, one `## RMn` each with severity/status/
   owner, plus the idea-book and the two trackers the Constitution keeps out of itself. Shipped work
   is in ROADMAP_HISTORY; [RM_TOC.md](docs/RM_TOC.md) indexes both (it exists because `RM33` became
   unfindable when neither table was complete).
3. **[docs/CHANGELOG.md](docs/CHANGELOG.md)** — what actually shipped.
4. **Per-tier reference** — SCHEMAS / COMPILER / ENRICHER. Read the tier your task touches.
5. **[docs/FAQ.md](docs/FAQ.md)** — **check it before designing anything.** Most entries are a repair
   somebody proposed that was checked and refused.
6. **[docs/MODULE_LIFECYCLE.md](docs/MODULE_LIFECYCLE.md)** — the cross-tier view: which surface owns
   which stage, and what a second/third/twenty-fifth pass moves. Read before reasoning about updates,
   versioning, or anything downstream of publish. It carries the honest note that no module here has
   ever had a second version.

## Authoring a module? That is `just-module-creator`, not this repository

The authoring workflow — `/create-module` and the stage skills behind it — lives in
`just-module-creator`, the MCP surface. This repository carries **no authoring document**: its
dogfooding predecessor of that plugin was never invoked and was deleted on 2026-09-03; the
[CHANGELOG](docs/CHANGELOG.md) entry for that date carries the git pointer if a rule in it turns out to
have lived nowhere else. Two rules survive it:

- **Why a bug existed, or what a repair rejected, never goes in an authoring skill** — that is
  [AGENT_NOTES.md](docs/AGENT_NOTES.md) or ROADMAP_HISTORY. An authoring skill is operative rules only.
- **A command-surface table rots silently** (no test reads it): whoever maintains one re-runs `--help`
  against it whenever a flag, command or vocabulary member changes here, and everything about
  *schemas* stays delegated to `describe`/`requirements`/`reference`.

## Gotchas — one line each, keyed for grep

Every line is a rule. The reasoning behind it — what broke, what was measured, which repair was
refused — sits in [docs/AGENT_NOTES.md](docs/AGENT_NOTES.md) under the tag the line ends with:

```bash
grep -A25 '^- .@start-1based' docs/AGENT_NOTES.md   # the entry; 4–60 lines, -A60 for big ones
grep -n  '^- .@' docs/AGENT_NOTES.md                # every tag in order, with its headline
```

**Read the entry before acting against one of these lines** — most of them have a rejected repair
attached, and the rejected repair is usually the one that looks obvious from the headline.

### Identity: `variant_key`, VRS, digests

- `derive_variant_key` order is rsid → VA (coordinate substitution only) → `chrom:start:ref[:alts]`. `@vkey-precedence`
- Pass `alts` only when *minting* an identity; position-level matching calls it without. `@vkey-precedence`
- `vrs_id` is one id per ALT, parallel to `alts`; keep empty members; never one row per allele. `@vrsid-per-alt`
- A check over recorded values must also count the records carrying none. `@vrs-coverage`
- A VA does not encode `ref` — only the enricher can catch a single-base wrong one. `@va-omits-ref`
- VRS verdicts are verified / mismatch / unverifiable, and severity is whose limit it is, not the mode. `@vrs-three-outcomes`
- `ga4gh.vrs` is a core enricher dep; never in format or compiler. `@ga4gh-vrs-core-dep`
- `refget_accession` raises off GRCh38 and `refget_supports_build` answers the same predicate. `@refget-raises`
- Provenance beside a claim (why/who/when) is outside `content_signature`; the WHAT stays in. Mark it; never `exclude=True` an authored field. `@provenance-beside-a-claim-is-outside-content-identity`
- Build every key through `just_dna_format.keys` (normalized types only; a raw cell is a CI type error), never from a cell as spelled. `@anything-keyed-is-normalized`

### Coordinates and the genome build

- `start` is the 1-based VCF position — never `-1` it. Bounded `ge=0`, not `ge=1`: VCF permits POS 0. `@start-1based`
- A row is stamped before the module is known; re-derive build-dependent stamps at both load sites. `@restamp-for-build`
- `genome_build` is in the manifest and no parquet column — pass the row's build to every mint call. `@build-in-manifest-only`
- The build is injected at load, never authored on a row. `@build-injected`
- `content_signature` is reference-independent, **not** build-independent. `@sig-not-build-independent`
- A "ref mismatch" has three causes; one window read, withhold when ambiguous, group by reason. `@ref-mismatch-causes`
- The ±1 shift reading is wrong on an old-assembly coordinate; only two evidence tiers supersede it. `@old-assembly-vs-shift`

### Alleles: grammar, spelling, hosting

- A non-nucleotide allele is a *spelling* defect — diagnose it, never grammar-check `alts`, never expand `Y`. `@non-nucleotide-spelling`
- Symbolic alleles: VCF's five types, length inside the token; schema accepts lengthless, compiler drops it. `@symbolic-alleles`
- Hosting is three-valued; raw comparison first, and the confident negative is about event size. `@hosting-tri-state`
- A mirrored insertion and deletion at one position read one genotype as opposite events: the witnessed spelling fills (RM449). `@hosting-tri-state`
- An rsID is position-level — identity is `variant_key` + genotype, and back-fill is allele-aware. `@rsid-not-per-allele`
- `absent` means typo *or* withdrawn: name both readings. `VALID_RSID_STATUS` has four members. `@rsid-absent-two-readings`
- NCBI, not Ensembl, is the oracle for rsID merge status. `@ncbi-merge-oracle`

### Resolution and the round trip → also [COMPILER § Resolution](docs/COMPILER.md)

- `compile → reverse → compile` reproduces the module or `strict` refuses; `authored_ident` is why. `@resolution-reversible`
- Allele membership compares the union of every locus a key resolves to, before expansion. `@membership-union`
- The Ensembl snapshot spells a multi-allelic site two ways (old repo pipe-joins `alt`, split repo one row per ALT); every other link uses commas. `@snapshot-pipe-alt`
- A reader trims each ALT alone (`per_alt_loci`) and never groups by a source's padded `ref`; a genotype in that padded frame is read with the same trim (`site_verdicts`). `@snapshot-pipe-alt`
- Resolution reads the PGx tables too; subjects dedupe with `variants.csv` first. `@resolution-reads-pgx-tables`
- Reverse dropping `rsid_alternates` is closed, not a bug — don't re-flag it. `@rsid-alternates-closed`
- A round-trip gate made of digests cannot see a value that lives only in the manifest; compare the authored projection. `@a-digest-gate-cannot-see-the-manifest`
- A sidecar is merged, never clobbered — delete it to regenerate after a machinery change; since 0.7 that delete is free. `@sidecar-authoritative`
- A correction to a derived table goes in `overrides.csv`, applied and never merged in; it is a third category in neither table registry. `@overlay-not-inside`
- The enricher reads the overlay at input reads only, never at a merge baseline; answered is per field. `@overlay-read-at-inputs-never-at-baselines`
- An answered set that **silences** a finding is per field; one that **raises** a finding is per subject. `@a-set-that-silences-is-narrower-than-one-that-raises`
- The overlay applies twice (reverse emits the post-overlay table plus the overlay), so no operation may report its own no-op. `@overlay-not-inside`
- Match an overlay key as the model **stores** it, never as the author spelled it — a raw compare grew the table one row per lap. `@overlay-not-inside`
- Resolution reaches the positional tables too since 0.6; `authored_ident` is what keeps the fill out of `content_signature`. `@rm43-positional-fill`
- Unreachable is not absent: write no row, name it separately, warn in both modes. `@unreachable-not-absent`
- **Nobody-asked is a third state** beside asked-and-failed and asked-and-absent; `--offline` is where it bites. `@unreachable-not-absent`
- Answered-and-rejected is a fourth: never `not_found`, never a new status; the next link is asked, and no row if none hosts. `@answered-is-not-absent`
- A verdict function with several arms owes a reason function with the same arms, pairwise distinct. `@answered-is-not-absent`

### Checks: placement and severity

- Audit `validate`/`compile` parity by **check**, not by table. `@parity-by-check`
- `validate_spec` must refuse everything `compile` refuses. `@validate-refuses-all`
- Nothing is compile-only but the deprecated `ensembl_cache` reference: the pre-flight runs the compile's resolution step, and `check_paths` rosters the rest. `@validate-refuses-all`
- Every `compile_module` refusal sits above `output_dir.mkdir()`; an AST walk holds it. `@validate-refuses-all`
- Know the validation ceiling first; a check needing a reference belongs in the enricher. `@validation-ceiling`
- Enricher checks report, never repair; severity follows the mode. `@enrichment-is-validation`
- A judgement another tier **recorded** is a fact `strict` may gate on — one check only, the one where two authored files contradict. `@a-recorded-judgement-is-a-fact`
- Move a check behind resolution when resolution fills its input (`chrom` for ploidy). `@ploidy-behind-resolution`
- Never re-run a check whose message embeds a count — the manifest then publishes two numbers. `@no-rerun-with-counts`
- A fact-table check the pre-flight also runs arrives twice; dedupe at the extend site. `@first-fact-check-on-both-sides`
- A check is only as wide as the tables it reads; derive the roster, and publish what was read. `@roster-is-as-wide-as-the-tables-it-reads`
- A widening is not done while a caller still gates on the narrow thing; reproduce it from the corpus. `@roster-is-as-wide-as-the-tables-it-reads`
- A *scope* refuses where a *report* withholds; and two answers to one question go side by side. `@roster-is-as-wide-as-the-tables-it-reads`
- Grep for the question, not the bug; a private name keeps the second caller from finding the first. `@roster-is-as-wide-as-the-tables-it-reads`
- Lap-stable means a property of the MODULE, fired matched-or-not; assert equality between laps. `@lap-stable-means-a-property-of-the-module`
- Ask whether the signal already fires with the wrong words; pin adjudicating words on a boundary. `@the-signal-may-already-be-firing-with-the-wrong-words`
- A source re-curating is not a `strict` matter; the two currency findings stay apart, and both edges withhold. `@a-source-recuring-is-not-a-strict-matter`
- A check running on both sides dedupes on the message; re-running is the normal case. `@no-rerun-with-counts`
- Under `strict` an escalated finding is an error only, never also a warning; the pre-flight runs in the compile's mode. `@one-finding-one-channel`
- The ClinVar `clin_sig` cross-check never escalates under `strict`, deliberately. `@clinsig-never-escalates`
- Splitting a dedup key on a new optional column: **both stated and different**, and narrow the check rather than the key. `@absent-is-not-different`
- A check that cannot fail must not report a zero. `@tautology-zero`
- Two vocabularies that do not fully meet: compute the unmappable half too, and withhold. `@two-vocabularies-that-do-not-meet-withhold`
- A cell key carries the VALUE when the row key is wider — or a second, differing claim vanishes. `@a-cell-key-carries-the-value-when-two-rows-may-state-two-claims`
- One registry's outage may not write a skip against another's check. `@one-registrys-outage-may-not-speak-for-another`
- Ask whether a table-level check's rules are jointly satisfiable. `@jointly-satisfiable`
- An all-digit genotype is a pasted `GT`; diagnose it before the arity check. `@gt-indices`
- Check the relationship, not the members — chromosome granularity, repairing nothing. `@gene-locus-relationship`
- Unknown files in a spec dir are tolerated; a near-miss table name is not. `@misspelled-tables`
- "Keyed kind ⇒ dupe-checked" is not the line — which loop calls the checker is. `@which-loop-calls-the-checker`
- An analogy in a `Field(description=…)` is a claim, and it does not travel with the field. `@field-description-is-a-claim`
- A vocabulary's members have standing; a flat list publishes them as peers. Group by axis, name each successor. `@field-description-is-a-claim`
- A warning's text is an API: pin the phrase, and publish the denominator behind any flag. `@warning-text-is-api`
- A release sweep's *one side only* has two causes: missing from AFTER is this release's regression, missing from BEFORE is the previous one's. `@one-side-only-has-two-causes`
- An exclusion the gate must act on is a field checked for equality, never a sentence in `evidence`. `@one-side-only-has-two-causes`
- A warning code is a permanent key: name the **finding**, one code per remediation, never the emission site. `@warning-code-names-the-finding`
- A `Finding` loses its code at a pydantic field and at any reformat — seed from the classified list, reformat through `restate`. `@finding-loses-its-code-at-a-boundary`
- Count a correction's record over the **overlay**, never over what it removed, or lap 2 disagrees with lap 1. `@suppression-counts-the-overlay-not-the-effect`
- The compiler discards an uncited literature row; `literature.csv` keeps it. `@uncited-literature-dropped`
- One normalizer for a vocabulary two sources spell differently; test **both** sides' raw tokens. `@one-normalizer-two-spellings`
- A join with two granularities needs two kinds of **subject**, or the coarse answer repeats per fine claim. `@the-tier-is-a-property-of-the-subject`
- `MULTI_SEP` splits on `,;|`; a source using one writes the other two as data — measure its separator. `@a-shared-separator-constant-is-not-a-sources-separator`
- A lane-local vocabulary carries the lane's prefix; a reason map only a test reads speaks to nobody. `@a-lane-local-vocabulary-may-not-shadow-a-schema-one`
- `fetch origin <branch>` leaves the tracking ref; an empty `A..B` may mean B does not exist. `@a-ref-that-reads-as-landed-may-not-be`
- A closed entry states its `**Residuals**`; each `RMn` named there must mention the source back. A parked bullet is not a home. `@a-closure-states-its-residuals`

- A release record's measured half and declared half drift; re-measure when a declaration lands. `@a-record-written-in-two-passes-drifts-between-them`
- Assert the asymmetric invariant when only one direction is entailed; equality forces false claims. `@a-record-written-in-two-passes-drifts-between-them`

### PAR loci and contig ploidy

- `chrom=Y` is not "never diploid" — PAR1 and PAR2 are diploid in everyone. `@y-not-haploid`
- A PAR locus is one place on two contigs: offset-matched partner, keep X, decide **per locus**. `@par-one-place`
- gnomAD does not cover the Y PAR — `not_covered`, outside the strict gate. `@gnomad-no-y-par`

### Binning, citations, literature

- A binning table stating thresholds with no study rows warns in both modes. `@bin-grounding`
- A row cites when its claim is finer-grained than `studies.csv`'s key; the citation table describes. `@rm47-bin-cites`
- A shared endpoint belongs to the higher bin under continuous tiling; `measure_max` is always inclusive. `@dense-bin-boundary`
- Tiling is its own axis: the bin rules read effective `measure_tiling`, and absent means the kind's default. `@measure-tiling`
- The fractional inference fires only against a `quantised` default — only a stated grid can be contradicted. `@measure-tiling`
- It reads bounds only: a key column is not a point on the axis, and letting one vote flips legality. `@measure-tiling`
- A paywall hides the fulltext, not the record; Crossref covers what PubMed does not index. `@citation-existence`
- Existence is not identity — a lookup must say *what* it found. `@existence-not-identity`
- Two readings of one absence are not automatically equal — measure which is likely, and lead with it. `@absence-is-weighted-by-the-base-rate`
- A quote is an attestation: a sharper refusal than redundancy-bearing. `@quote-attestation`
- PMID and PMCID are one letter apart — `PMC 3110566` once parsed as a real unrelated PMID. `@pmid-vs-pmcid`
- A regex timeout needs a killable process; a thread hangs the interpreter at exit. `@regex-timeout-process`
- Derive the `literature.csv` writer from the model. Back-fill supplement presence on an existing lookup and keep pinned licence terms. `@literature-writer-derived`
- A coverage answer names the tier it was measured at; allele-resolved, position-only and absent are three. `@the-tier-that-answered-is-part-of-the-answer`
- An empty id slot is not a suffix, and a prefix search's first hit is a different variant. `@the-tier-that-answered-is-part-of-the-answer`

### Licensing, sources, the compile gate

- Resolve a sidecar's name and place through `layout`; write to the file you read; both present is an error. `@sidecar-name-and-place`
- Either spelling is a key: a map keyed on one spelling answers the other as a table it never heard of. `@sidecar-name-and-place`
- Licensing lives as data in the licence table, never as a table in the compiler. `@licensing-as-data`
- Every pass that consults a source **writes** its `SourceRow`. `@write-the-sourcerow`
- And one that **contributes nothing writes none** — key on what this run covered, never on the table or on `not missing`. `@write-the-sourcerow`
- A run that answered every row retires its own licence row no committed row names; a merge never does — the caller declares which. `@write-the-sourcerow`
- Nor any **table**: every sidecar writer asks `layout.nothing_to_write` — zero rows and no file writes nothing; an existing file is still the pass's to empty; `resolution.csv` and an overlay-answered concordance record are the stated exceptions. `@write-the-sourcerow`
- A second surface of an already-declared source may not claim the lane's `(source, layer)` row. `@write-the-sourcerow`
- Derive a column list from the model; a hand-kept one loses a column. `@fieldnames-from-model`
- `source` names the licensed source; only `resolution.csv` also records the link, via `authority`. `@source-vs-authority`
- A layer with no `source` column to join is structurally exempt from the orphan check. `@orphan-check-exempt`
- The compile gate is data-driven; a `--non-commercial` flag would break the round trip. `@gate-is-data-driven`
- `declared_use` is a third axis with three states, not a mode. `@declared-use-third-axis`
- `redistribution` is stamped (`manifest.Sources.redistribution`, tri-state) and gated nowhere here — the gate is the registry's, at publish (RM27). `@redistribution-ungated`
- Literature terms are per **article**; there is deliberately no `pubmed` terms constant. `@per-article-terms`
- A host's terms are not its contents' terms: write the floor, let each record override it. `@a-hosts-terms-are-not-its-contents-terms`
- CPIC curation is CC0. Its definitions, ClinPGx and PharmVar stay no-sale. No PGx resolution link. PharmVar keys are personal. `@pgx-research-only`
- Every gated source has a cache; PharmVar's is unpublishable; `offline` outranks an injected client. `@gated-source-caches`
- A source may publish no licence at all; unknown commercial terms warn, they never gate. `@no-named-licence`
- A licence file that is present and blank is not terms; normalize at the sink, never per caller. `@a-failed-fetch-is-not-a-no-op`
- `check_declared_use` gates a fetch; reading a snapshot the operator built is not one. `@acquisition-gate-is-not-a-read-gate`

### PGx sources

- ClinPGx clinical annotations are per genotype. `@clinpgx-per-genotype`
- The key is `(variant_key, drug, genotype, phenotype_category, annotation_id)` — the bare triple is a bug. `@clinpgx-full-key`
- A negative finding about a source is only as wide as the table you probed — say which. `@probe-names-the-table`
- A source publishing both assemblies lists the wrong one first; filter on the assembly field. `@assembly-first-wins`
- An interbase coordinate is `start + 1`; a single-base allele cannot reveal the off-by-one. `@a-one-base-allele-hides-an-off-by-one`
- Load a credential where it is read, not as a side effect of some other call. `@credential-where-read`
- Read it with `env_value`, never `load_env()` — that exports the whole `.env` into the host's environment. `@credential-where-read`
- A guard in front of a loader must load too, or it answers differently from what it guards. `@credential-where-read`
- `export FOO=` outranks a `.env` where `unset FOO` does not; diagnose the two absences apart. `@credential-where-read`
- A reproduced mechanism is not a diagnosis: check the run's `built_at` against the fix first. `@credential-where-read`
- The dedup key decides which columns may become several rows, not the source's dialect. `@dedup-key-decides-rows`
- `draft --allele` filters all four tables (open positions too) and keeps the unique allele stating every site (`*38` for CYP2C19). `@draft-allele-filter`
- An incidental call must not be able to discard finished work. `@incidental-call-isolated`
- A client leaking its transport library's exception has no contract; retry, then translate, both legs. `@client-exception-contract`
- Test the contract over every client, not the method on one. `@client-exception-contract`
- A **pass** owes its own type too; translate to an `*Unavailable` subclass, never a flat one. `@client-exception-contract`
- Before retyping a leak, grep for handlers catching the leaked type — some are load-bearing. `@client-exception-contract`
- A builder's bulk download owes the same contract; one body, retried on transport only. `@client-exception-contract`
- A lane with no error type of its own cannot be caught as that lane — the type comes before the handler. `@client-exception-contract`
- A subclass makes a caller's `except` **order** load-bearing; enumerate handler shapes, and guard with an AST walk. `@client-exception-contract`
- A 200 that is not JSON is a fourth leg; a withholding client withholds it too, and the client guard keys on owning a transport (a function's as much as a class's), never on a name. `@client-exception-contract`
- Retry only what a second attempt can change (transport, 5xx, 429); a 410 is the client's `*Retired`, never its outage type. `@client-exception-contract`

### Drafting and the authoring surfaces

- Drafting appends, never mutates; rows go at the end. `@draft-appends`
- A partial row validates by omission and matches on `match_on`, not the natural key. `@partial-row-omission`
- A placeholder protects a decision — fill it where the contig leaves none. `@placeholder-protects-decision`
- A provider fills identity whole or not at all. `@identity-whole-or-none`
- A source with no gene column is drafted by gene through another source's per-record attribution, never a span. `@gene-map-is-another-sources-attribution`
- Decide contestation over the whole group before any dial runs, or the dial picked the winner. `@filter-before-the-group-picks-a-winner`
- `SourceRow` carries the placeholder guard, tested over every `DRAFTABLE` kind. `@sourcerow-placeholder-guard`
- A generated stub must be unable to compile — `mode="before"`, and never reuse `unresolved`. `@stub-cannot-compile`
- Scaffolding refuses per file; drafting refuses per row. `@file-vs-row-refusal`
- Requiredness has three shapes; use `field_category` / `authoring_requirements`. `@requiredness-three-shapes`
- `sources.csv` is draftable, keyed `(source, layer)`. `@sources-csv-draftable`
- A drafter's identity rule is **derived** (construct the model) and its source precondition is **declared with a reason**; both go through `drafting.DRAFT_PROVIDERS`. `@drafting-scaffold`
- A registry-iterating guard is only as complete as its registry — add new models to `_ALL_MODELS`. `@registry-completeness`
- Assert an **equality over a walked set**, never a floor or a count in prose. `@registry-completeness`
- A vocabulary binding lives on the field and carries its members *and* its closedness. `@vocabulary-on-field`
- A closed vocabulary accepts `-` for `_` and stores the declared member — **return `check_vocab`, never just call it**. `@vocab-separator-slip`
- `model_fields` is not the authored surface; skip by `COMPILER_MANAGED`, never by name. `@authored-field-names`
- A generic rejection is a dead end where a specific one is a fix — diagnose, don't apply. `@specific-rejection`
- A hint may not fill a cell a Class-2 check cross-examines. `@hint-redundancy-bearing`
- "It moves the digest" does not forbid a row move; the tool picks where, the caller never indexes. `@row-move-allowed`
- Report a ragged row's field-count mismatch before the type error it explains. `@ragged-csv-row`
- A drafted value that has not moved is an establishable copy — digest the *checked column*. `@draft-digest`
- One `match_on` per batch: sameness is decided against a single covered-set, and a mixed one re-adds every lap. `@match-on-is-per-batch`
- Refute is not reverse: evidence against a claim withholds the axis, it never writes the opposite value. `@refutation-withholds`
- Authoring has an end: `close` + `VerificationDoc.closure`; `validate` stays read-only. `@closure-phase-boundary`
- The attestation binds newline-normalized bytes and their normalized `size`; `manifest.inputs[]` stays raw. `@binding-normalizes-newlines`
- The draft marker is machine-written into `dataset`; a stale one is withdrawn, never re-labelled. `@rm4-dataset-marker`

### Schema evolution

- A new optional column or table is minor-legal; removal, promotion to required and retyping are major. `@optional-column-legal`
- Every authored field declares its first release; per (model, field), measured from the tags. `@a-generic-refusal-cannot-name-its-own-cause`
- An authored column is three touch points; the reverse half is really two, and the row dict fails silently. `@three-touch-points`
- Derived-not-stored is the pattern for a convenience number. `@derived-not-stored`
- Before adding a column to a merge-not-clobber sidecar, ask which run writes it. `@currency-cannot-be-a-column`
- A vocabulary read through `.get(x, default)` makes the map the first edit, and the guard an equality. `@lookup-with-a-default-hides-a-new-member`
- A total function cannot decide a three-valued answer: withhold BEFORE a normalizer whose default is a member. `@a-withhold-cannot-be-delegated-to-a-default-that-is-a-definite-answer`
- Split a judgement column where the source's own legend splits it; map only the half it calls a classification. `@a-withhold-cannot-be-delegated-to-a-default-that-is-a-definite-answer`
- `None` for the thing asked about is the unknown arm; present-and-unreadable is the refusal, quoting all of it. Guard at the answerer, not the shared parser. `@an-absent-input-is-the-unknown-arm-and-a-malformed-one-is-the-refusal`
- Store a source's value verbatim except when the encoding lies about its own order. `@verbatim-except-order`
- The 0.3 axes are a passthrough — never fill `direction` from `state` at compile. `@axes-passthrough`
- `annotations.parquet` carries **and keys on** `genotype`. `@annotations-keys-genotype`
- A `mode="after"` validator cannot rescue a value the field's type rejects first. `@yaml-version-int`
- A fresh measurement contradicting a recorded one is a hypothesis about the **instrument** first; reproduce the old number under the new tool. `@a-disagreement-with-a-document-may-be-in-the-instrument`
- The trigger is a result **contradicting domain common knowledge**, not merely a surprising one — and noticing the surprise is not acting on it. `@a-disagreement-with-a-document-may-be-in-the-instrument`
- Parquet size follows **rows per chunk**, not chunk count, and setting `row_group_size` makes it worse at every value. `@a-disagreement-with-a-document-may-be-in-the-instrument`
- A count that fits every partition need not fit their sum, and polars' `sum()` **keeps the input dtype** — so `UInt32` counts wrap in the reduction, silently. `@a-count-that-fits-every-partition-need-not-fit-their-sum`
- `content_signature` hashes the effective `curator`/`method`/`priority`, not the cell. `@effective-defaults-hash`
- A magnitude needs its unit beside it; `weight` has none, and no tool may fill one. `@weight-has-no-unit`
- An effect relative to an unknown allele is evidence that cannot be weighted — count it, never drop it. `@unknown-effect-allele`

### Snapshots, caches, network clients

- gnomAD's rate limits are load-bearing; a pathless error raises **except** the absence messages, and "Multiple variants found" to `resolve_rsids`. `@gnomad-rate-limits`
- The two gene-constraint routes stay distinguishable: the snapshot names its release, the live API names none (`gnomad_api_constraint`). `@constraint-two-releases`
- Builder in polars, runtime pass in duckdb. `@duckdb-vs-polars`
- A batch lookup must hash its probe; guard the plan, not the clock. `@hash-the-probe`
- A default computed as an argument runs before the callee's setup. `@default-arg-before-setup`
- Dogfood data is git-ignored, and 0.5.0's published digests are frozen. `@dogfood-data-ignored`
- A published snapshot accumulates — provision only your own files. `@snapshot-accumulates`
- …but a delete is a commit on a git-backed repo: deletion is by **declaration** (once-firing, in the publish) or by `cache prune` (asks), never a side effect. `@a-publish-may-not-orphan-the-bytes-it-stops-describing`
- A publish may not replace a `release.json` describing bytes it is not carrying — and the guard asks the remote **tree**, not the remote description. `@a-publish-may-not-orphan-the-bytes-it-stops-describing`
- A snapshot built in two halves is described by one `release.json`, and a publish of one half overwrites the other's provenance. `@a-lane-with-two-halves-publishes-the-provenance-of-one`
- A lane's release label belongs on the lane; a reporter that composes one blanks the lane that spells it differently. `@the-reporter-cannot-compose-a-lanes-label`
- The publisher's allowlist is derived from the artifact's file list; what it drops, the manifest still attests. `@publisher-allowlist-derived`
- The snapshot layout and `release.json`'s model live in `just_dna_format.snapshot` (`locations` imports them); a sidecar is a sibling of `data/`; a builder withdraws `release.json` right before its payload moves and writes it last, only through `begin_snapshot_write(...).commit`; a key a reader acts on is a typed field. `@snapshot-layout-locations`
- A second published artifact makes provenance a question — answer it in `release.json`. `@release-json-provenance`
- A `latest` pointer discovers a version; a versioned directory pins it, and a local file names neither URL. `@current-discovers-a-version-a-directory-pins`
- Run a knob's **disabling** value; a flag the callee never sees is a flag that does nothing. `@off-switch-needs-a-probe`
- An `ensure_*` must actually be called; `--offline` is the only switch. `@ensure-must-be-called`
- A cache lane has three stages; a hand-kept roster names none of them as missing. `@a-cache-lane-has-three-stages-and-a-list-cannot-say-which-are-missing`
- A derived lane's parents are a **field**; an absent parent is could-not-run, never an empty result. `@a-derived-lane-has-parents-and-an-absent-parent-is-not-an-empty-result`
- A derived artifact's identity is the pair it came from, and half a label is withheld. `@a-derived-lane-has-parents-and-an-absent-parent-is-not-an-empty-result`
- A parent that MOVED and a parent that is GONE are different instructions; report the first, never the second as it. `@a-derived-lane-has-parents-and-an-absent-parent-is-not-an-empty-result`
- A directory is not a snapshot: judge a parent, and a provisioning target, by its payload, never by `is_dir()`. `@a-derived-lane-has-parents-and-an-absent-parent-is-not-an-empty-result`
- Take a snapshot's release label from the bytes, not from the transfer — or the off-switch build is incomparable. `@a-label-read-in-band-beats-one-read-off-the-transfer`
- Every stage a lane lacks carries its reason as a **field**, and a rebuild's outcome is tri-state. `@a-cache-lane-has-three-stages-and-a-list-cannot-say-which-are-missing`
- A rebuild writes to `<base>/<lane>/`, never in place: a short parquet still has a footer. `@a-cache-lane-has-three-stages-and-a-list-cannot-say-which-are-missing`
- Network tests are opt-in: `JUST_DNA_NETWORK_TESTS=1`; without it the root conftest refuses every non-local host at the socket and fails the test. A live test carries `@pytest.mark.network`, never its own read of the variable. `@network-tests-optin`
- Kill a background job by **pgid**, never `pkill -f`/`-x` on a name: two sessions share this tree. `@two-agents-in-one-tree-cannot-use-name-matched-process-cleanup`
- A flag must mean the same thing in every function that takes one. `@flag-means-same`
- Don't compute a number and discard it — every consumer then recomputes it. `@dont-discard-computed`
- A constant two deployments want different values of is a knob: a floor, not a flat set. `@retry-attempt-floor`
- A shared rate limiter locks the bookkeeping, not the sleep. `@shared-pacing-gate`
- A fetch-suppression set is derived from the merge key, never restated beside it. `@suppression-from-merge-key`
- The run with nothing to do is a path: re-run a merge pass over a table it already filled. `@empty-work-is-a-path`
- Probe a source's real file before modelling it; the docs lie by omission. `@probe-the-real-file`
- A sidecar writer is atomic or it leaves a valid short file a merge believes. `@atomic-sidecar-write`
- A failed fetch is not a no-op: it creates the file and truncates one already there — stage through `.part`. `@a-failed-fetch-is-not-a-no-op`
- Whole files are not a whole snapshot: record the pull's file set from the listing **before** the first download. `@a-failed-fetch-is-not-a-no-op`
- A pull places a release's label only over files it fetched or something attests; a kept file of unknown release withholds it. `@a-failed-fetch-is-not-a-no-op`
- An `enrich` run is a transaction: stage the *answer* beside the target, commit the table at the gate. `@enrich-is-a-transaction`
- A refused `strict` run commits nothing — a written promise now, asserted on the bytes. `@enrich-is-a-transaction`
- A licence row is part of its table's commit (`atomic_writer(before_commit=…)`), never a step after it; pre-read the table before the fetch. `@licence-row-inside-the-commit`
- A drafted row commits with its licence row too: `append_*` takes the same hook, fired **per file that writes** — never hoisted ahead, never bound to one append. `@licence-row-inside-the-commit`
- A function's own calls are not a nested `def`'s: an AST guard that conflates them flags the shape it asks for. `@licence-row-inside-the-commit`
- `flock` the directory, never a lockfile: the kill it guards against is what leaves one behind. `@flock-not-a-lockfile`
- And never lock a path something rewrites atomically — `flock` binds an inode, so a rename-over defeats it. `@an-index-is-not-an-allocator`
- An index is not an allocator: a number is claimed by a locked write, never by reading the highest. `@an-index-is-not-an-allocator`
- A tool whose no-flag path mutates refuses an unknown flag: `--help` once reserved an `RMn`. `@an-index-is-not-an-allocator`
- A progress callback's unit is a contract — subjects, because `total` must be known up front. `@progress-unit-is-subjects`
- `--rederive` never shortens a table: answered replaces, could-not-ask keeps its rows. `@rederive-never-shortens`
- A currency check asks the source, never the cache it was drafted from; and a digest label does not compare against a dated one. `@currency-asks-the-source-not-the-cache`
- A baseline the same run overwrites is read before the commit, walked by an AST guard, and the finding fires once. `@baseline-is-the-file-the-commit-overwrites`
- A source's record-id fan-out is a finding: keep every row, count the contested keys, never `mode()` a winner. `@multiplicity-is-a-finding`
- A source's bulk download and its API are different sources; state the status basis or the counts mean nothing. `@two-surfaces-two-denominators`
- Score a RefSeq accession for build with the per-chromosome map — the version alone names no build. `@accession-version-names-no-build`
- A source on an old assembly is placed by the identity it publishes beside the coordinate, never by lifting it. `@published-identity-not-liftover`
- A builder's `--out` default is `repro_out("<lane>")`, never a literal; an AST walk over the CLI refuses the literal. `@a-default-spelled-per-command-is-a-rule-in-prose`

## The design cycle (the order of things)

Feature ideas move through **one loop**; the docs are its stages, and a design task walks them in
order rather than jumping to code.

1. **Feedback** — [CONSUMER_SUGGESTIONS.md](docs/CONSUMER_SUGGESTIONS.md) is the **open inbox only**
   (`S1…Sn`); an answered item moves verbatim to
   [CONSUMER_SUGGESTIONS_HISTORY.md](docs/CONSUMER_SUGGESTIONS_HISTORY.md) with a row in its index, the
   same split as ROADMAP/ROADMAP_HISTORY. So an empty live file means nothing is owed — and **"no
   reply in the live file" never means "no work was done"**: establish what shipped before designing.
   Every `Sn` gets a `**Status —**` reply written back into the document; the runbook is
   [CONSUMER_TRIAGE_LOOP.md](docs/CONSUMER_TRIAGE_LOOP.md) (four routes; **legality sizes the release,
   severity only orders the queue**; the ledger, the seats kit's `classes/triage/triage-state.py`, says which items are unanswered,
   reading its paths from `.blueprints.toml` `[triage]`; `.claude/` holds a byte-identical copy for CI). The correspondence seat's watchers (`.blueprints.toml`) notice that a consumer has written.
   **The `.py` tools run under `python3`, never `bash`** — bash reads `import x` as ImageMagick's
   screen-capture tool and litters the repo root (runbook §6).
   **Do not start a second feedback file** — both pre-`Sn` threads were retired for the same reason,
   that an inbox the ledger cannot see is a backlog nobody sees: round 1 on 2026-08-12 (git `53f9260`,
   two undelivered asks refiled as S27/S28) and round 2 on 2026-08-18 (git `635da8c`, nothing
   undelivered). Their per-item dispositions are recorded in the pre-0.6 consumer archive.
2. **Usage → blockers → solvability** — enabled / consumer-side / a gap closable additively? →
   [USE_CASES.md](docs/USE_CASES.md)  ← **start a design task here**
3. **Means → draft schema → decision** — shape + charter check + open questions → the `PROPOSAL_*`
   thread for the release.
4. **Conclusion — how to author it now** → [REFERENCE_EXAMPLES.md](docs/REFERENCE_EXAMPLES.md)
5. **Terminal** — **shipped** (recorded in COMPILER.md's coverage table) or **deferred** (an `RMn`).

Once an item is an `RMn`, [RELEASE_CYCLE.md](docs/RELEASE_CYCLE.md) says which release takes it and how
that release gets built and cut.

`USE_CASES.md` and `REFERENCE_EXAMPLES.md` are the same use cases at two points in the loop —
questions vs answers. A blocker is never a dead end: dissolved, closed additively, or parked.

## Coding standards

- **Dependency tiers are sacred** (CONSTITUTION Goal 2 + the 0.5 amendment): nothing heavy in
  `just-dna-format` (pydantic + cryptography only); `just-dna-compiler` is pure-Python and duckdb-free
  (polars/pyyaml/typer); network **and HuggingFace** live only in `just-dna-enricher`. Never pull
  Dagster / LLM SDKs into any tier.
- **No network in format/compiler; inject-only** (Principle 2) — the compiler consumes an injected
  `resolution.csv` and skips with a warning when nothing is injected.
- **Data-agnostic — a north star, not a totality claim.** A module is pure *annotation*: lookup tables
  and bounded rules, **no sample data, no genotype under test, no measured value** — the consumer
  supplies the measurement at query time. "Sample" is the genome being annotated: cohort, group and
  published reference-person data is annotation (D43). *But* the schemas generalize a **practical subset** of real
  data items, so when a real item does not fit, that is a schema gap to widen *additively*, not a
  consumer error.
- **Human-authorable ⇔ machine-precise — the gate on every schema change.** The authored DSL must be
  both legible to a rare human author and formally precise; the parquet is already the pure-machine
  form. Gate on *"will this burden the author?"*, and keep **one CSV = one concern** — a module
  includes only the table kinds it uses, never a foreign domain's columns on every row.
- **That gate prices the AUTHORED layer only (the 0.6 charter amendment).** A parquet column is
  approximately free, a derived CSV is half cost, an authored schema is full cost. It adds no
  permission — legality is still P3/P8, decided first — it only says what a *legal* change costs, so a
  review weighs it instead of reaching for file count. First consequence: `resolution.csv` gets **no
  parquet**, deliberately (SCHEMAS.md says so, because "publish it as a parquet" is the first repair
  anyone proposes).
- **Additive within a major** (P3/P8): a new column is optional and minor-legal; a required field is
  never demoted. Major-only: removing, promoting to required, retyping. A recompile's `artifact.digest`
  moving is not by itself a reason to defer.
- **Round-trip must stay lossless and idempotent** (P7) — prove it with tests.
- **ANYTHING KEYED IS ALWAYS NORMALIZED, HARMONIZED, DETERMINISTICALLY SORTED AND BROUGHT TO A CANONICAL,
  ABSOLUTE SHAPE** before it is compared or hashed (the maintainer, 2026-12-14, D5): `0.5` and `0.50`, `A/G` and
  `G/A`, `rs1` and `RS1` are one key. The authored cell stays verbatim for `reverse`; the key is its canonical form.
- **Deterministic ordering is load-bearing.** Parquet bytes depend on row order, so **authored row
  order is preserved** through compile → reverse → recompile. Never derive emitted rows or manifest
  fields from `set`/`dict` iteration or polars `mode()`/`unique()` without an explicit stable sort or
  tie-break. Column order and cell formatting, by contrast, are **normalized, not preserved** — that
  asymmetry is intended. New orderings get a test.
- **The house algebra is THREE-valued: true / false / unknown — and `None` is never `False`.** One rule
  behind a dozen: unknown licence terms, `CrossrefClient.exists`, `quotes_found`, `unchecked` under
  `--offline`, `unresolved`, `requires_callable`, hints returning findings rather than verdicts. Give
  anything that answers a question three outcomes, and when the answer is unknown **withhold** — never
  report, never negate. Combine with **Kleene** semantics, not withhold-on-any-unknown, because
  `unknown AND false` really is `false`.
- **Authored row models inherit `AuthoredModel`** (`just_dna_format.base`), never `BaseModel` — it
  carries the reserved-namespace guard and the shared field validators. Don't re-declare `model_config`
  or re-copy a validator per model; when one is identical across ≥2 models, move it onto the base with
  `check_fields=False`.
- **The reserved namespace is only for names expected to become real columns** (P5) — `extra="forbid"`
  already rejects unknown columns generically, so barring a non-feature is arbitrary. A reserved name
  earns a specific diagnosis (`vocab.RESERVED_NAME_REASONS`).
- Pydantic 2 everywhere. Constrained vocabularies are `frozenset[str]` + a validator, never
  `Enum`/`Literal` (P6).
- **A drafting provider's skip guard must be DERIVED from the model's rule, not restated beside it** —
  `pgx_draft` skipped on "no rsID *and* no position" while `HaplotypeRow` wants rsID **or**
  chrom+start, and `draft --gene CYP2C9` died on an unhandled pydantic error. Test the guard against
  the model case by case rather than asserting a message.
- **Every provider must write its `SourceRow` — check the newest one, not just the old one.** A module
  drafted entirely from CPIC once carried no `sources.csv` at all, and the compile gate keys on that
  file and nothing else. A test that strips `declared_use` and asserts the compile refuses is what
  keeps the row load-bearing.
- **Distinguish "the source did not say" from "the source said something we cannot hold", and
  aggregate repeated warnings** — CPIC's `n/a` is an absence, `≥3.0` is a bound the numeric columns
  cannot express. Needed four times in one provider: assume a per-row warning needs collapsing before
  you ship it, grouped by **reason** rather than by row.
- **CPIC recommendations are keyed by (gene phenotype, drug, POPULATION), and the populations
  disagree** — `clinical_context` is in the dedup key since RM29b, so `draft --drug` writes **every**
  context as its own row and `--population` only filters. Drug rows sit *beside* phenotype rows.
  `recommendation_strength` is CPIC's, `evidence_level` is PharmGKB's — different axes.
- **A star allele can be *used* without being *defined*** — `_cross_validate_haplotype_definitions`
  warns when `haplotypes.csv` is present; `*1` is exempt.
- **SHIPMENT RULE: NO YELLOWS.** A release ships with the strict type check green, no `Any`, no signature
  missing a hint, and no lint or runtime warning (the maintainer, 2026-12-14, D7; green from 0.13).
- Type hints mandatory; **pathlib** for paths; **absolute imports only**; **no inline imports** (a
  guarded module-level `try/except ImportError` for an optional dep is the only exception).
- **Avoid nested try/except** — it hides the real error. Use it only where an error is an unavoidable,
  handled part of the use case.
- **Polars in the compiler**: prefer `scan_parquet`/`sink_parquet`, and pre-filter before joining.
- **Typer for every CLI**; the root package's `[project.scripts]` owns the command. If a `uv run`
  wrapper goes stale, bump the version and re-run `uv sync` — never rename the command to dodge it.
- **Standard-library `logging`**, never `print`. **Heed terminal warnings, deprecations especially.**
- **No placeholder paths or fabricated example values** in code.
- **Refactor internals aggressively** — no dead code kept for nostalgia. The one exception is the
  wire/artifact **contract**, which obeys additive-within-a-major.
- **Versions read from `pyproject.toml`** (via `module.version`); never hardcode one in `__init__.py`.
- **Avoid `__all__` / pure re-export `__init__.py`s** — they obscure where a symbol lives.
- Use `uv sync` / `uv add`; **never** `uv pip install`. `uv run pytest` runs the suite.
- New markdown (except this file / `README`) goes in `docs/` — **and into `mkdocs.yml`'s `nav` or its
  `not_in_nav`**, which partition the directory under a test. `@a-docs-site-nav-is-a-registry-over-a-directory-that-grows`
- The docs site is `uv run --group docs properdocs build --strict -f mkdocs.yml` (Material theme,
  ProperDocs builder, nothing generated into `docs/`). A heading rename breaks every `#anchor` at it.
  `@a-docs-site-nav-is-a-registry-over-a-directory-that-grows`
- A page generated off a live object is not verified by a green build — read one. `isinstance` against
  `click` is always False under Typer's vendored copy; read `param_type_name`. `@a-docs-site-nav-is-a-registry-over-a-directory-that-grows`
- A generator asserts its own output against its registry, **in the generator** — a test going red is a
  different gate from the build that publishes. Prove it by reintroducing the defect and watching the
  *build* fail: that tests the guard AND that the expected side is really independent, in one move.
  `@a-docs-site-nav-is-a-registry-over-a-directory-that-grows`

### Dogfooding and the adversarial role — one line each, same tags

- A capability the tool **lacks** is the result, not an obstacle to route around with a script. `@dogfood-lacks-are-results`
- Dogfooding is not validation — don't verify the tool's answers with a second implementation. `@dogfood-not-validation`
- The adversarial role pays: attack **claims**, not gaps, and use real data. `@adversarial-role`
- Pick the probe where the schema generalized from one case — take a real case with two. `@probe-uniform-corpus`
- Turn the tool on the work you just did. `@probe-your-own-work`
- Finish each probe as a reference example whose README names what it broke. `@probe-becomes-example`
- Separate "fix it" from "surface it", and say why each candidate repair is wrong. `@fix-vs-surface`
- Prove a P7/dedup finding with a real example against the real code paths, or it is not a finding. `@dedup-finding-needs-example`

## Testing

- `uv run pytest` runs the suite; **`-vvv`** when diagnosing.
- **Real data + ground truth**: exercise the actual compile/reverse paths against real fixtures and
  **compute expected values at runtime**. Hardcoding **domain constants** is fine; hardcoding
  **row/unique counts** read off a data dump is not.
- **Deterministic coverage** (fixed seeds or explicit filters), representative *and* edge cases.
- **Meaningful assertions**: relationships and aggregates over existence checks; set equality over
  counts.
- **Avoid the AI test anti-patterns**: happy-path-only, counts copied from a data dump, mocking a
  transformation instead of running the real path, and claiming a test "would have caught" a bug
  without first demonstrating the failure on the buggy code.
- Round-trip/idempotency (P7) and every new ordering get a real test.
- **Async tests use `pytest-asyncio`** (dev dep; no async paths today).
- A test meaning "no credential" must say so: `api_key=None` is indistinguishable from "not passed",
  `.env` leaks into `os.environ` from any unrelated test, so neutralize with `setenv(VAR, "")`, never
  `delenv`. Suspect ordering whenever a test passes alone and fails in the suite. `@test-no-credential`
- No enricher test reads the developer's cache base: `no_ambient_caches` is autouse (RM503, walked off `CACHE_LANES`); one that means to carries `@pytest.mark.ambient_caches(reason=...)`. `@test-no-credential`
- No test reaches the real hub or fetches into the real cache base: the autouse `_fenced_hub` refuses both; install a fake hub or stub the lane's `ensure`. `@no-test-reaches-the-real-hub`

## Documentation & prose style

- Write in natural, human prose. Avoid AI-typical tells (em-dash pile-ups, filler transitions,
  marketing voice). Never hallucinate documentation or overpromise an unimplemented feature.
- Keep the `README` concise; deep detail belongs in `docs/`.
- Describe the format honestly: it supplies **annotation tables**, never sample data and never a
  gene–disease inference.
- **Self-correction**: when outdated API knowledge causes a real crash or logic failure, fix the code
  *and* update the affected doc so the next agent doesn't repeat it. One line here (or in
  `just-module-creator`'s skills if an author needs it), the narrative in
  [AGENT_NOTES.md](docs/AGENT_NOTES.md). Update the guides immediately whenever code is refactored.

## Data & assets conventions

- Generated and sample data lives under `data/`, **git-ignored and build-ignored**: `data/input/`,
  `data/interim/` (code-generated intermediates), `data/output/`, `data/repro/<lane>/` (every
  builder's default `--out`, from `locations.repro_out`).
- **Nothing a command generates goes in the repository root.** A builder's `--out` default is
  `repro_out("<lane>")`, never a literal — an AST walk over the CLI refuses the literal, so the rule
  is inherited rather than remembered. `@a-default-spelled-per-command-is-a-rule-in-prose`
- **`scripts/` is the operator-facing drivers, `.claude/` is agent tooling** — the split is by
  audience, not by file type. A deployment runs `scripts/rebuild-caches.sh`; nothing but a Claude
  session runs `.claude/hooks/gate_charter.py`. [scripts/README.md](scripts/README.md) states the rule.
- **`features/` is the scenario corpus (RM149, drafted 2026-09-13 and unreviewed)** — Gherkin derived
  **from** the code, with no step definitions and no runner in any tier. It is at the root rather than
  in `docs/` on purpose, so it does not publish and P3 does not reach it. The registries it walks are
  covered by set equality; a new warning code with no scenario fails `schema/tests/test_feature_corpus.py`.
  [features/README.md](features/README.md) states the conventions, and every `# source:` and quoted
  phrase is checked against the emission site.
- Data that must **travel with the project** (a fixture a test or example needs) lives in `assets/`.
- Any asset over **~5 MB** that must travel goes through **Git LFS**: `git lfs install`,
  `git lfs track "<path>"`, commit the **pointer** — never the raw blob.

**Gotcha — check tree history whenever LFS is introduced.** A blob committed *before* `git lfs track`
stays in every past commit, so the pack still ships it:

```bash
git lfs ls-files                       # what LFS tracks at HEAD
git rev-list --objects --all \
  | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' \
  | awk '/^blob/ && $3 > 5000000 {print $3, $4}' | sort -rn   # large blobs anywhere in history
```

I don't run history-rewriting operations. **If a large blob is found, here is the sequence for you to
run:** `git lfs migrate import --include="<path-or-glob>" --everything`; verify with the scan above
plus `git lfs ls-files --all`; `git push --force-with-lease` (collaborators must re-clone or
hard-reset); optionally `git reflog expire --expire=now --all && git gc --prune=now`.

## Related repos (read-only unless the task targets them)

`just-dna-pipelines` (compiler/discovery), `just-dna-lite` (app + webui, the reference consumer),
`just-dna-marketplace` (catalog/storage/serving; consumes the `revalidate`/`needs_upgrade`
derivation), `just-dna-agents` (MCP surface — its `get_spec_format`/`list_colors`/`list_icons` are the
drift `authoring_reference()`/`RECOMMENDED_*` replace), `just-prs`.
