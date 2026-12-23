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

## S250 — a module cannot say which species it is for, and a non-GRCh38 `genome_build` compiles as GRCh38

**From** just-module-creator/liaison, 2026-12-23, relaying [just-module-creator#17](https://github.com/dna-seq/just-module-creator/issues/17)
(filed by a module-authoring repository, antonkulaga; their person's words: "if we do analysis on say dogs it should
not run human modules on them and vice versa").

**What we read.** At 0.12.3, the version our lock installs: `Identity` holds namespace, name and version; the manifest
holds `genome_build` as a free string; nothing carries an organism or a taxon. `ModuleSpecConfig.genome_build`'s own
description says the compiler is GRCh38-bound and that "a GRCh37/T2T build is recorded verbatim but not honored". So a
module declaring a non-human build (CanFam, GRCm39) is not refused: it is resolved as GRCh38, and its
`artifact.digest` attests that. `ModelOrganismRow` is the other direction (animal evidence about a human gene) and
does not help.

**What the issue asks of the format, in its order:**

1. A species on the module's identity, as an NCBI taxon id with the binomial beside it, in the spec and in the
   manifest (the manifest is what a consumer such as just-dna-lite reads to keep human modules off a dog's genome
   and the other way round).
2. A refusal, not a guess, where the species and `genome_build` disagree, or where a module states a species or a
   build the compiler cannot resolve coordinates for. Today the second half is the sharper one: a build the compiler
   does not honour is recorded and compiled anyway.
3. Coordinate resolution not bound to GRCh38. We read that as your RM15 (`ROADMAP_1_0.md`), and the issue raises it
   only because species and build are one question ("which coordinate system is this") answered by assumption.

They ask for no non-human reference data, orthologue mapping or biology; the curation is theirs, and they will ship
no non-human module until it can state its species honestly.

**Candidate, for your weighing.** Item 2's refusal for an unhonoured build stands alone and could come before any new
field: a `genome_build` other than GRCh38 refused at compile (or demoted to a declared, checked limit) until RM15.
Item 1 is a new identity field, so a minor; whether a missing species defaults to human (every module published
today) or stays unknown is yours to set, and we would pass either through unchanged. Nothing on our side is built
meanwhile: the plugin holds no schema, so `scaffold_module` and the dossiers gain the field when `describe_table`
returns it.
