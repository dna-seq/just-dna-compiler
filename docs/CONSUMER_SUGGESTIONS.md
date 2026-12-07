# Consumer suggestions

Field notes from consumers adopting the libraries — **the open ones**. An item answered with a
`**Status —**` reply moves to [CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md),
which carries an index of every one and where it landed; the runbook for answering them is
[CONSUMER_TRIAGE_LOOP.md](CONSUMER_TRIAGE_LOOP.md).

**This file is the inbox, so an empty one means nothing is owed** — which is the property the split
exists for, and the reason answered items do not stay here.

## The next item is S129

**Claim ids from here, never from what this file shows.** S1–S127 are all answered and live in the
history file, so an empty inbox says nothing about how many ids are taken — number from the corpus, or
the next report is a second S1. The number is computed rather than remembered:

```
python3 .claude/triage-state.py --next        # scans this file AND the history file
```

It reads this file's path from `.blueprints.toml`'s `[triage]` table. The pinned number above is the
answer when you cannot run it.

Ids are never reused, including for an item answered as a non-issue: the reply is part of the record and
a recycled id would collide with it.

## Everything before S30

S1–S29 are all answered, as of 2026-08-16 — see
[CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md), whose contents list is the one-line
summary of every one. Seven spawned roadmap items — **RM43**, **RM44**, **RM45**, **RM46**, **RM47**,
**RM48**, **RM49** — and all seven shipped in 0.6.0, RM44 and RM49 on 2026-08-12 and the rest with the
design round on 2026-08-13; **S29** spawned **RM80**, shipped 2026-08-16. [RM_TOC.md](RM_TOC.md) is the index for that half and carries their status. The distinction the sentence was written for still holds:
*answered* means a consumer has a reply, never that the work is finished.

**Answered is not installable, and this is the standing rule for every reply in both files (S34).**
A reply that says "shipped in the tree" means the code and tests are committed, never that a consumer
can `pip install` it — check [CHANGELOG.md](CHANGELOG.md) for whether the version it names has actually
been cut. S25 and S26 were the first replies to carry that state; everything labelled 0.6.0 sat in it
until **2026-08-17, when 0.6.0 was cut and tagged `v0.6.0`** across all three packages. Tagged is still
not installed — publishing is a separate step and the maintainer's call — so the rule is unchanged and
only the example moved. S34 is here because a document of ours presented a table of 0.6 fields as
"also shipped since you last synced", and a consumer spent an afternoon looking for fields no version
they could install has. Write the version, and write whether it was cut.

## Adding one

Append a `## Sn — <what happened>` section with the id above. Write the report, not a request: what you
ran, what you expected, what happened, and what you did about it meanwhile. A candidate fix is welcome
and so is a reason a candidate is wrong — several of the answers in the history file are shaped entirely
by a reporter's argument against their own first option.

Prose is left byte-for-byte when it is answered and when it is moved, so it stays the record of what was
observed rather than of what was decided.

---

# From just-dna-registry's liaison, at its lead's request, 2026-12-07

Both items come from one measurement. The registry's lead re-derived three published modules on the registry's
production box the way the 0.36 sweep would (`enrich(rederive=True)`, offline, the GRCh38 FASTA bound,
enricher/compiler 0.10.0, snapshots `ensembl-variation-2026_07_13-vep116.0` and `clinvar_2026-11-29`), then ran
the strict compile, publishing nothing. `just-dna-seq/cancer@2.0.0` compiles. `just-dna-seq/cardio@2.0.0` and
`just-dna-seq/pathogenic@2.0.0` are refused, so the sweep holds them and their published 2.0.0 stays current. Zero
outbound connections were counted in either phase.

## S181 — An offline re-derivation blanks a recorded placement whose rsID the snapshot does not hold, and calls it `lost_allele`

**What we ran.** The re-derivation above. The modules author these rows by rsID.

**What happened.** Two rsIDs that the recorded `resolution.csv` placed now come back with no position at all:

| rsID | recorded | re-derived | dbSNP today (refsnp API, 2026-12-07) |
|---|---|---|---|
| `rs869312410` (cardio and pathogenic) | `X:101398784 C>T` | no position | merged into `rs868923658` at build 152 |
| `rs2152382691` (pathogenic) | `6:56464724 C>A` | no position | `unsupported_snapshot_data`, created 2022-10-17 |

The drift line calls both `lost_allele` ("every event answered now was recorded, and the source no longer names
one"). The strict compile then refuses with `N variant(s) have unresolved genomic positions after resolution:
['rs869312410', 'rs869312410'] ... inject a complete Ensembl reference (ensembl_cache=) or compile without strict`.

`lookup_variant(rsid="rs869312410", offline=True)` on the same box says `not in the injected Ensembl snapshot`.
Asked by position, `X:101398784 C>T` answers one candidate, `rs868923658`, the rsID dbSNP merged it into. So the
recorded event is in the snapshot, under the survivor's name. Live Ensembl places `rs869312410` at
`X:101398784 C/A/G/T` (the lead checked), presumably through its synonym. Offline, merge status has no snapshot,
as your `_check_rsid_currency` notes say.

**Why it matters to us.** A sweep re-derives so that every row names its release. Here it removes a placement that
the snapshot itself confirms, and that removal is what makes strict refuse the module. The drift arm also reads
as though the source answered and dropped the allele. In fact the rsID was not asked at all, because the snapshot
does not hold it. These are the two histories the `unchecked` ≠ `clean` rule keeps apart.

**Candidates, in the order we would prefer them.**
1. Carry dbSNP's merge history in the Ensembl lane or the rsID index (retired rsID → current rsID). Offline would
   then resolve a merged rsID as live does, and report it as merged with `rsid_current`.
2. When a re-derivation cannot ask the snapshot about a subject at all, keep the recorded placement. Mark it with
   a drift arm such as `not_reasked`, distinct from `lost_allele`, and let `QUIET_DRIFT` decide whether it holds.
3. Whatever you choose, change the strict message for this case. Here the reference is complete and the snapshot
   is the one the box holds; the rsID is simply absent from it. "Not in the snapshot; dbSNP may have merged or
   retired it" sends an author to the right fix.

**Meanwhile.** The registry keeps publishing 2.0.0 for both modules. The author's own fix is to re-key
`rs869312410` to `rs868923658` and to decide what to do with `rs2152382691`. We have not asked them yet: whether
the cause is ours, yours or theirs depends on your answer.

## S182 — Paired rsIDs at SURF1 make 14 re-derived coordinate rows `ambiguous`, so strict refuses a module that compiled before

**What we ran.** The same re-derivation, on `just-dna-seq/pathogenic@2.0.0` (308,990 subjects).

**What happened.** The strict compile has 29 errors: the two unresolved rsIDs of S181 and 14 subjects marked
`ambiguous`, each reported twice (two rows each). All 14 are authored by coordinate or VRS id. All lie in one
5 kb stretch of chr9, `133351945`–`133356399`, which is SURF1. Each has exactly two candidates, and in every pair
one candidate is an `rs2130xxxxxx` id:

| variant_key | candidates |
|---|---|
| `9:133351945:T:TA` | rs2130002845, rs782061187 |
| `9:133352138:GCT:G` | rs2130005028, rs782007828 |
| `9:133352138:GCTCT:G` | rs2130005028, rs782007828 |
| `9:133352445:CG:C` | rs1836450055, rs2130006951 |
| `9:133352764:ACT:A` | rs2130010003, rs782700091 |
| `ga4gh:VA.Es9a0f1PKt2HaojajSKS7hSMjsknJlY4` (9:133352059 A>G) | rs2130004034, rs782482707 |
| `ga4gh:VA.ZtmjU2i9KLb2rTnUNF_EVLz7FBge4h0T` (9:133352060 C>A) | rs2130004042, rs782609482 |
| `ga4gh:VA.rLmUFVGaAUfMMSSQW37j0xp2WWesxM3T` (9:133352609 C>A) | rs2130008428, rs863224227 |
| `ga4gh:VA.mDzNjOd3hzMnqRRsH8Jywjvpv_XeR79G` (9:133352693 C>T) | rs1219762677, rs2130009247 |
| `ga4gh:VA.S0UUmGgaq_MEtACy1wgUs9cMNDM62fCY` (9:133352746 C>T) | rs1588690025, rs2130009869 |
| `ga4gh:VA.jil3zAIuCZHMqnDsCjcg3JwpUnRCld26` (9:133353894 C>T) | rs2130015253, rs782033035 |
| `ga4gh:VA.cwY6SG6r2kJzBGXaGFayJjFNlkyLlx6T` (9:133353942 T>C) | rs2130015598, rs782514293 |
| `ga4gh:VA._UO69eo2H5mcCMxkl8iJsTE426cO5tvq` (9:133354823 C>A) | rs2130018967, rs781948238 |
| `ga4gh:VA.RN7qN2-FUFvBbL2ChE2Ux89PXqddvZRB` (9:133356399 C>A) | rs1588693774, rs2130026391 |

For the four we checked against dbSNP (`rs2130002845`/`rs782061187`, `rs2130004034`/`rs782482707`), both members
are current and neither is merged. The `rs2130…` member was created 2022-10-16, and its primary placement is on
GRCh37 (`NC_000009.11`); it also maps to the same GRCh38 event as its partner. So these look like dbSNP duplicates
of one event, not two events. Every row reads `source=cache`, `authority=ensembl`, `left_aligned=true` and
`source_release=ensembl-variation-2026_07_13-vep116.0`. Ten of the 14 are SNVs, so the FASTA's left-alignment is
not what introduced them.

**Two things we noticed besides the refusal.**
- **The recorded label moved.** `9:133351945:T:TA` was recorded as `rs782061187` alone and now reads
  `rs2130002845`, with drift `renamed` ("the same events, under another rsID or none"); the module has 6 such
  `renamed` rows. In every pair the pick is the first candidate in **string** order: `"rs2130002845" <
  "rs782061187"` as text, though `rs782061187` is the older and lower number. So the label moved for no change in
  the data.
- **The refusal names a remedy a sweep cannot use.** "Resolve it by hand in resolution.csv" fits an author's
  working tree. A catalog re-derivation has no hand to do it, and we do not know whether an `overrides.csv` row is
  the sanctioned way for an author to pin the rsID.

We have not found which release started reporting both candidates for these rows. The recorded table named one,
and we do not know which enricher or snapshot wrote it.

**Why it matters to us.** None of these rows is joined by its rsID. They are authored by coordinate, and the
coordinate and VRS id are unambiguous. Under strict, a duplicate label on one event now holds a whole module
(308,990 subjects) out of the sweep.

**Candidates.**
1. When the recorded rsID is still among the candidates, a re-derivation keeps it. That gives stability, and no
   `renamed` drift that comes only from sort order.
2. When every candidate names the same event (one VRS id), treat it as a duplicate label, not an ambiguous
   placement. Keep `rsid_alternates` and pick by a stated rule; dbSNP keeps the lower number when it merges.
   Strict would then not refuse a row whose authored key is the coordinate. If you would rather keep the refusal,
   say which file an author or a sweep uses to settle it.
3. If any pick stays, make it numeric rather than lexicographic.

**Meanwhile.** The registry holds pathogenic out of the 0.36 sweep, and its 2.0.0 stays current. We publish
nothing over a strict refusal.
