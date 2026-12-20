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

# From the forge, issue #57 (just-dna-curation), 2026-12-20

## S222 — the symbolic-allele grammar does not say where a `<DEL:n>` record sits, or whether a repeat is normalised before matching

*Filed 2026-12-20 as [dna-seq/just-dna-compiler#57](https://github.com/dna-seq/just-dna-compiler/issues/57) by
antonkulaga for just-dna-curation; taken into this inbox by triage on 2026-12-20, its body verbatim below.*

The symbolic-allele grammar (`<DEL:n>`, 0.6/RM5) spells what an author may write, and takes its meaning from VCF 4.4 §1.4.5/§5 by reference. Two facts a writer needs are therefore available only by following that reference, and both cost us a wrong decision today while curating a pharmacogenetic panel.

**1. Where the record sits.** `validate_allele`'s docstring says the length rides inside the token and that a lengthless token is refused by the compiler, but not that the record is anchored on the padding base *before* the deleted sequence. Reading the validator alone, we concluded that `<DEL:1>` should sit at the position of the deleted base, to share a `variant_key` with the haplotype's other line at that site. A consumer (just-dna-lite's `phenotype_caller`) correctly reads `start + 1` as the first deleted base, so our reading would have defined a deletion one base along from the real one — valid to every validator, and wrong. We caught it only because that consumer's code was read.

**2. Whether a consumer normalises before matching.** For a deletion inside a repeat, the same event has two legitimate spellings: left-aligned, and as the clinical source writes it. For one allele here, Ensembl places the event at 94,942,206–94,942,222 and CPIC writes `g.94942213_94942222del` — one deletion, two spellings. A genome file is left-aligned by convention. Nothing in the grammar says whether an authored `<DEL:n>` is matched as spelled or normalised first, so an author cannot tell which to write. That allele is currently unwritten in our data rather than guessed.

**What would close it:** two sentences in `validate_allele`'s docstring (or wherever the grammar is described for authors) stating the anchor convention explicitly, and stating whether normalisation happens before matching — or, if the second is a consumer's choice rather than the format's, saying that it is, so an author knows the spelling is not determined by the format.

Both are documentation of an existing decision as far as we can tell; we are not asking for a behaviour change.

Context, for anyone who wants it: `just-dna-curation` commits c8d697ca (the definition written under the corrected reading) and `modules/statin_response/panel_additions/SOURCES.md` (which records the rejected alternative and why).


