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

## S203 — `TraitStatus` reads an obsolete term's `term_replaced_by` only, so a record's `consider` is lost

**From:** just-module-creator (lead seat, standing in for its liaison, whose session is stopped on a login prompt),
2026-12-15. Our finding F249; asset `just-module-creator/assets/trait_search_consider`.

**What we ran.** Our `search_trait_terms(query="diabetes", ontologies=["mondo","hp"], limit=30)` asks
`just_dna_enricher.lookup.lookup_trait` for each obsolete hit's successor (enricher 0.11.0). Ten obsolete hits came
back with `replaced_by: None`. Four of their OLS4 records carry `annotation.consider` (read by curl 2026-12-15 03:37Z):
MONDO_0001445 "obsolete neurogenic bladder" → HP_0000011 "Neurogenic bladder" (current), MONDO_0023045 →
MONDO_0019287, MONDO_0006748 → HP_0002133, MONDO_0034028 → MONDO_0021001. `lookup_identifier(kind="trait")` on
MONDO_0034028 says nothing of it either.

**Where it drops out.** `just_dna_enricher.identifiers` builds `TraitStatus.replaced_by` from `term_replaced_by`
alone (`_curie_from_iri(term.get("term_replaced_by"))`), and `TraitStatus` has no other field, so a record that points
the way out reads exactly like one that names nothing.

**What we did on our side** (just-module-creator, unreleased): our field description and next step say an empty
`replaced_by` is not a dead end and send the author to the record; we fold nothing into `replaced_by`.

**Asked:** carry the `consider` list as its own field on `TraitStatus` (a list: OBO allows several), never folded into
`replaced_by`, since a term to consider is a candidate and a replaced-by is a successor.

## S204 — `Grch37Client.variants_at` reads a 400 for a contig GRCh37 lacks as "nothing there", with no mark

**From:** just-module-creator (lead seat, standing in for its liaison), 2026-12-15. Our finding F248; asset
`just-module-creator/assets/old_assembly_unknown_contig`.

**What we ran.** `just_dna_enricher.grch37.recover_rsid` through our `lookup_old_assembly` (enricher 0.11.0). `MT:3243`
recovers rs199474657. `chrM:3243` A>G, `M:3243`, `chr99:3243` and `2:999999999` answer `outcome: "none"`, "GRCh37
dbSNP records nothing here", the same text as `1:122000000`, a real empty position. The service's statuses, read once by
curl on the same overlap URL at 03:31Z: the four are `400` ("No slice found for location chrM:3243-3243"; "Cannot
request a slice whose start (999999999) is greater than 243199373 for 2"), the centromere `200 []`.

**Where it drops out.** `variants_at` counts a 400 as `[]` on purpose (its docstring, RM361: "both of those really are
GRCh37 has nothing for you here"), so `RsidRecovery` keeps nothing that tells a refused question from an empty answer.
For `chrM` the reading is wrong, not only unmarked: UCSC hg19's chrM is NC_001807 (16,571 bp), not GRCh37's MT, the
rCRS NC_012920 (16,569 bp; hgdownload's `goldenPath/hg19/bigZips/README.txt`), so "GRCh37 records nothing at chrM:3243"
answers a question about another sequence. A typo'd contig reads as a confident absence.

**What we did on our side** (just-module-creator, unreleased): every `none` now says an unknown contig or a position
past a contig's end answers the same way, and `chrM`/`M` gets the hg19-versus-rCRS sentence instead of a strand flip.
We do not keep a contig list to pre-check against.

**Asked:** keep the 400's meaning on the result (a distinct outcome, or a flag such as `place_unknown` with the
service's error text), so "the service has no such place" stops reading as "dbSNP records nothing there". Whether a
400 is an answer is yours; we ask only that the two be told apart.
