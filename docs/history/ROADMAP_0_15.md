# Roadmap — 0.15 (closed)

**Closed on 2026-12-27, when 0.15.0 was cut.** Its row's 42 items shipped (RM282, RM309 and RM709 canceled with no code;
RM747's symbolic half and RM724's code shipped too and stay open), after two review rounds (on 4cb0af04, then on the merged
fixes), the fixes each placed before the cut built into the release, the rest placed in the patch after 0.15.0 or in 0.16.
The file's other minors moved to [ROADMAP_0_16.md](ROADMAP_0_16.md).

**What this file is.** The open minors' scope: what 0.15 builds (an odd minor, fixes and decided work), what is placed in
the even minor after it (0.16), and the methylation minor, undated. Each item states why it is here. The file is named for
the release that will decide its contents, as [ROADMAP_0_14.md](ROADMAP_0_14.md) was; the 0.15 cut moves it to
`docs/history/` and opens the next one with what is left. Opened at the 0.14.0 cut (2026-12-25) from ROADMAP_0_14.md's
open blocks; 0.14's shipped items are in [ROADMAP_HISTORY.md](../ROADMAP_HISTORY.md) § The 0.14 minor.

| Minor | Theme | Items |
|---|---|---|
| **0.15** (the odd minor after 0.14) | fixes and decided work; it cuts only once the three consumers have integrated 0.14 (D24) | Placed in 0.15 as RM_TOC records each, at the cut: RM675, RM680, RM682, RM686, RM687 and RM688 (their 0.15 builds read by the pm 2026-12-25), RM689, RM690 to RM693 (D39), RM710 (the pm, 2026-12-25); the 0.14 review round's fifteen classes, RM695 to RM709, each a minor sized by the pm 2026-12-25 (the round's placements are in [history/ROADMAP_0_14.md](ROADMAP_0_14.md)), among them RM706: a human-only pass refuses a module on an animal build that states no species, replacing 0.14's warning; RM711 and RM713, residuals of RM689 and RM691, RM714, the ClinVar rebuild, RM715, RM702's residual, and RM716 and RM717, just-dna-lite's two findings on the diplotype ambiguity list, RM285, MITOMAP's `VUS*`, and RM718 and RM719, residuals of RM692 and RM710 (the pm, 2026-12-25), RM721 (CPIC's terms, RM282's survey), and its residuals RM723 (four examples re-drafted) and RM724 (the published `cpic` card); RM727 and RM728, just-dna-registry's two findings on the preview (S279). RM709 is canceled: its build showed the rule it called unreachable can hold |
| **0.16** (the even minor after 0.15) | features | RM648, RM653 parts 1 and 3, RM660, RM670, RM674, RM683 part 2 (only by wrapping sources others publish, D38) |
| **methylation** | after 0.10, undated until the PacBio samples are in hand | RM317–RM319, RM433, RM56, RM65, RM66 |

Everything here is **additive under Principles 3/4/8**; an item waiting on a version belongs in
[ROADMAP_1_0.md](../ROADMAP_1_0.md). The 0.14 minor's own record (its scope and the review round's placements) is the closed
[history/ROADMAP_0_14.md](ROADMAP_0_14.md).

**Three of these are not work at all.** RM84's own half shipped in the 0.6 PT2 batch, and only the consumer's
discovery half is open. RM67 is a documented divergence, numbered so it stays findable and does not get re-probed. The
Gherkin corpus (RM149) is **frozen**; its entry says why. All three stay here, so that a reader meets the reasoning
instead of re-deriving it.

Indexed in [RM_TOC.md](../RM_TOC.md), which is the complete list and the place to look an item up.

---

---

# 0.15's scope

An odd minor: fixes and decided work (RELEASE_CYCLE.md § Tic/tac). The table's **0.15** row lists the items placed in it,
each with its entry in [ROADMAP.md](../ROADMAP.md); the review round's fifteen are sized (the pm, 2026-12-25), and the pm starts the minor.

## Who lands what, and when (the pm's roadmap-check, 2026-12-27)

Dates are estimates, never commitments. The lead gave its own on 2026-12-25; the pm brings this table up to date daily. Read on 2026-12-27: every open item has an owner, and a date or a named condition.

| What | Lands by | Who | Waits on |
|---|---|---|---|
| 0.14.2 on PyPI: RM681, RM712, RM720, RM643, RM644 | done 2026-12-25 | lead | |
| 0.15's last planned item merged, and the consumers' preview sent (11806eca) | done 2026-12-25 | lead, correspondence | |
| 0.15 published | 2026-12-28 (the lead's estimate) | lead | round 2's fixes, RM723 and a green full suite. D24 is met: just-dna-registry, just-dna-lite and just-module-creator have all integrated 0.14 (2026-12-26). The lead publishes it (D3) |
| 0.16: RM648, RM653 parts 1 and 3, RM660, RM670, RM674, RM683 part 2, RM731, RM732 part 2, RM741 to RM746, RM747's insertion half, RM748, RM750 | after 0.15 is published | lead builds, pm scopes | 0.15 |
| RM724, RM727, RM728 | on `0.15`, done 2026-12-26 | lead | |
| Round 1's fixes: done 2026-12-27. Round 2's (next sections) with RM747's symbolic half, then RM723 | 2026-12-28 (the pm's estimate) | lead | nothing; RM723 goes last, in case the maintainer opens other CPIC tables |
| 0.14.4 on PyPI, merged into `0.15`: RM729, RM730, RM732 part 1 | done 2026-12-27 | lead | |
| RM733 to RM740 and RM749, the patch after 0.15.0 (the review's small classes) | 2026-12-31 (the pm's estimate) | lead | 0.15 on PyPI |
| 0.14.3 on PyPI: RM725, RM726, S280's fix | done 2026-12-26 | lead | |
| RM317 to RM319, RM433, RM56, RM65, RM66 | no date | pm | the PacBio samples, reported in hand by the maintainer |
| the 1.0 items ([ROADMAP_1_0.md](../ROADMAP_1_0.md)) | no date | pm | the maintainer calling a major |

## The review round of 0.15 (round 1, on 4cb0af04), as the pm placed it

All four reports, 2026-12-26. The reviewers' texts are the lead's. What holds the cut is RELEASE_CYCLE § Minors, step 5.

**Before the cut:**

| Class | Ruling |
|---|---|
| B1-a: two pairs that make claims in different contexts no longer count as disagreeing, so a phase group 0.14.2 published is lost | Blocks: a missing withhold signal, introduced by RM708. A context one pair states and the other does not is unknown, never agreement. Repair as proposed for the `phase` and `identical` kinds. The `open` kind keeps 0.14.2's shared contexts. RM708's counts on a CPIC draft must not move; if they do, it comes back to the pm |
| B1-b: `just-dna-compiler signature` prints a hash for a spec whose `module_spec.yaml` cannot be read | Blocks: a wrong identity with exit 0, where 0.14.2 crashed. Raise with the loader's own error, for bytes that are not UTF-8 and for malformed YAML |
| Species 1: human rows written before the author states the species survive, and a strict compile publishes them | The small repair blocks, because RM706's refusal now sends authors down this path: the refusal names the pass's own file and its row count when it holds rows, and says to delete it. A known issue covers the rest. The compile warning is a new code, 0.16 |
| GWAS A: an unread study's reason comes from the exception type | Blocks: the members' meanings cannot be narrowed after the release. A 404 on the study record is a new member `no_study`, both readings named (mistyped, or withdrawn). A 404 on a file the listing named is `mismatch`. A 4xx other than 404, 410 and 429 is a new member `refused`: a re-run will not help. A file that changed while it was read is `unreachable`, since a re-run clears it; one that ends inside a gzip member stays `mismatch`. The exceptions' types do not move |
| Lanes L1: a cache base or token set only in `.env` is no longer found by two internal readers | Blocks, as RM719 did: both sites, with the test that each internal reader agrees with `cache status`, and the walk. It makes L3.3's sentence true again |
| Format C2: `sv_call_verdict` accepts an extent row placed at another variant | Before the cut: the function is new, and a public function's refusals should not grow after its release. The same `ValueError` when both starts, or both contigs, are stated and differ |
| Format C3, the text half | CONSUMING.md's recipe selects by `variant_key` and `keys.key_allele`, before anyone copies it |

RM724's `CacheLane.dataset_card` and the `dataset_card=` keyword stay public: without them a Python publisher would upload `cpic`
with no terms on its card. L3.1, L3.2, L3.4 and L4 are done.

**The patch after 0.15.0, one item per class:** format C5 and C6, GWAS B, C and D, lanes L2 (only a matching strong ETag on the
206), L5 (the four CPIC tables named, a table outside them refused) and L6.

**0.16, one item per class:** the compile warning for a derived table whose source does not cover the module's species, species
C2 to C5, and format C4. Species C2 is a known issue in INTEGRATION_0_15 § 3: a misspelt build such as `canFam6` with no species still
reads as human in the enricher, and only the compiler's "unknown genome_build" warning says so.

**One short second round.** GWAS A adds two public members, so one reviewer reads the merged fixes only
(`4cb0af04..` the candidate), beside the full suite. It is the last.

**RM695's premise, measured** (the pm, 2026-12-26): a harmonised indel line states REF as the other allele. Fourteen studies drawn at
random from the GWAS Catalog's host, the first 1.5 MB of each file; eight carry indels (seven in the current layout, one
legacy). Of 320 indels sampled from those eight, dbSNP's own REF settles 215, and all 215 agree; none has the effect allele as REF.
The rest settle nothing: 64 sites where dbSNP holds changes in both directions, 39 with no usable record, 2 whose size dbSNP
does not list. The other allele matched GRCh38 at all 320. Both harmonisation codes met (10 and 11) are in the sample. It covers
the start of each file only, so one contig per study. RM695 ships as built; its candidate 2 (withhold) is not needed.

## The review round of 0.15 (round 2, the last, on 4cb0af04..b719156f), as the pm placed it

One reviewer, 2026-12-27. Everything not named here checked clean, RM708's counts on CPIC drafts among it.

**Before the cut:**

| Class | Ruling |
|---|---|
| R2-1: a 416 reads `refused`, whatever request it answered | Blocks, for round 1's reason: the members cannot be narrowed after the release. A third repair, which closes all three cases and moves no exception type: the pass's handler already sets the member apart from the type, so it reads the range of the request the 416 answered (`exc.__cause__.request`). A range from byte 0 is `mismatch`, because only an empty file refuses it. A later start is `unreachable`: the file shrank, or the host would not resume. Rejected: (a) alone, which leaves the empty file in the wrong member, and (b), which moves the type |
| R2-1's note: a 408 | `unreachable`, in the same condition: a timed-out request may succeed when repeated, so `refused` ("a re-run will not help") is false of it. What `net` retries does not move |
| R2-2: `enrich` on an animal module logs "Delete files from human runs" about the module's own sidecar | Into 0.15, which introduced it: followed, the advice could delete an author's placements. The advice becomes a separate attribute that only a refusal prints; neither `enrich`'s log nor its strict message carries it |
| RM747, the symbolic half | Into 0.15. RM730 made it reachable: after an edit to a `<DEL:n>` length alone, `strict` passes the row on a verdict about another event. The key carries the ALT for a symbolic allele, through an optional argument of the public helper |
| INTEGRATION_0_15's two slips, and `signature`'s refusal naming a flag it lacks | The lead's, as proposed; the refusal drops the pointer |

RM747's insertion half is 0.16. Re-keying it in place would make `strict` refuse a valid module until it is enriched again, so the
compiler must go on accepting the old key where no ALT was recorded. RM748 is 0.16 (a public function that begins to raise, after the
consumers' preview) and RM750 is 0.16 (a pinned phrase); both are known issues in INTEGRATION_0_15 § 3. RM749 goes in the patch after
0.15.0, with the `mypy-protobuf` pin. `opentargets`' `no_study` gets its sentence in ENRICHER.md in 0.16. `SpeciesMismatch.cause` keeps
its default: a call written for 0.14 meant exactly that case.

0.14.4 does not wait for RM747: the case needs a length edited after `enrich` and no second run.

**The audit passes** once the rows above are merged with their tests, the lead has read them, and the full suite is green. There is no third
round, and the lead needs no further word from the pm to publish (D3).

## The consumers' preview and the parked items

**The consumers' preview: 0.15 runs one** (the pm, 2026-12-25, D25: a fix minor runs a preview when it makes a consumer move
something). It does in three places: a human-only pass refuses an animal module that states no species, where 0.14 warned
(RM706); structural-variant rows get a matching rule and new refusals (RM688); and CPIC's licence row changes, which the
registry's publish gate reads (RM721). INTEGRATION_0_15 is due when the last planned item merges, the correspondence seat
sends it that day, and reports go through the pm's triage until the cut. Rejected: no preview, the usual course for a fix
minor.

**Parked items.** Each names in its entry what unparks it. The pm re-reads those conditions when it scopes each minor, next at
0.16's.


## RM747 — how it left 0.15

The symbolic half, a recorded `authored_event` for a symbolic allele binding its ALT list, shipped in 0.15.0. The insertion
half (a spelled-out insertion's ALT edited alone) is placed in 0.16 by the pm, and the item is open in
[ROADMAP.md](../ROADMAP_HISTORY.md#rm747--a-recorded-authored_event-binds-the-authored-contig-start-and-ref-but-not-the-alt-so-an-alt-only-edit-keeps-a-stale-same_event).

## RM724 — how it left 0.15

Its code, `CacheLane.dataset_card` and the `dataset_card=` argument of the snapshot publisher, shipped in 0.15.0. The card
itself is uploaded to the published `cpic` snapshot after the 0.15.0 publish, on the pm's sign-off (D41), and the item stays
open in [ROADMAP.md](../ROADMAP_HISTORY.md#rm724--the-published-cpic-snapshots-dataset-card-states-the-old-cc-by-sa-no-sale-terms-for-all-of-cpic)
until then.
