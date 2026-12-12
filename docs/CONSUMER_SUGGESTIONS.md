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

## S190 — `reverse_module` tells a library caller nothing about the attestation and closure it drops: the notice exists only as `logger.warning`

*From just-module-creator (liaison), 2026-12-12, on the tester's probe F212. Compiler 0.10.0 installed; plugin 0.48.31
over the host's MCP connection. `reverse_module` and `_verification_loss_notice` read the same on `origin/main` today.*

**What ran.** A copy of our `assets/reference_examples/hfe_hemochromatosis` (its `verification.json` carries a closure
and nine check records): compile, `reverse_module` on the artifact, `module_signature` on both specs, recompile.

1. The first compile's manifest holds the closure and the checks under `verification`.
2. `reverse_module` returns the output `Path`. The signatures match and the recompile reproduces the original
   `artifact_digest` and `content_signature`: the fixed point holds.
3. The recompile warns *"This module records no closure"* and its manifest's `verification` is `null`. The reversed
   tree has no `verification.json`.

**The gap.** `reverse_module` knows it dropped them and says so, with the remedy, in
`_verification_loss_notice`: *"... the reversed spec will carry neither ... Re-run the enricher on %s to re-attest, and
close it yourself"*. But the notice goes only to `logger.warning`. Its own comment says *"losing it invisibly is the S16
silent-success shape"*, yet a library caller sees it only by scraping a log. Over MCP, our tool answers with the path
and a matching signature, and the agent first learns of the lost closure from a later compile's warning, without the
re-attest remedy. The helper is private, so we cannot call it ourselves without reaching into a private API.

**Candidates.** (a) `reverse_module` returns a small report (the path, plus what was dropped: `closure`, `checks`
by name, and the notice text) instead of a bare `Path`. (b) A public function that reads an artifact's
`verification` and answers what a reverse of it would drop, so a caller can ask before or after. (a) is the one we
would pick, since the reverse is the moment the loss happens. Either way the text stays upstream's and we pass it
through.

**Meanwhile.** Our tool's answer does not carry the notice. Our half (passing it through) is our lead's. Reproduction:
just-module-creator `assets/reverse_drops_attestation_hfe/` (`f8559bb`).

## S191 — `FrequencyRow.variant_key` says it matches the weights key, but for rsid-authored rows it matches neither weights column, and an indel's key matches nothing

*From just-module-creator (liaison), 2026-12-12, on the tester's HFE probe. Format and enricher 0.10.0 installed; the
`variant_key` description and `frequencies.py`'s key derivation read the same on `origin/main` today. A question,
not a defect claim: the key may be meant this way, and then the description is what moves.*

**What ran.** `refresh_sidecar frequencies.csv` on a copy of our HFE reference example (16 allele rows), then a
compile, then a join of `frequencies.csv` against the compiled `weights.parquet`.

| `frequencies.variant_key` (16) | in `weights.variant_key` | in `weights.vrs_id` |
|---|---|---|
| 14 substitutions, keyed `ga4gh:VA.…` | 2 | 14 |
| 2 indels, keyed `chrom:start:ref:alt` | 0 | 0 |

The two indels are rs765804978 (`6:26091518:ACC:A`) and rs1199530060 (`6:26094198:GGCACTACGTCTTA:G`). In
`weights.parquet` their `variant_key` is the authored rsid, and their `vrs_id` holds the minted
`ga4gh:VA.IyTe10e…` / `ga4gh:VA.gvxHoI0…`. Each frequency row's own `vrs_id` cell holds that same minted id, but its
`variant_key` is the coordinate key, because `frequencies.py` calls `derive_variant_key(None, chrom, start, ref, alt)`
and case 3 takes every indel.

**Why it matters.** `variant_key`'s description is *"Coordinate-derived identity of the allele (matches the
post-expansion weights key)"*, and `frequencies.py` says it uses `derive_variant_key` *"because that is the key the
compiler's weights rows carry after expansion"*. A consumer that believes it joins `variant_key` to `variant_key` and
gets 2 of 16. Joining on `vrs_id` gets 14, and still misses both indels unless it joins the frequency row's `vrs_id`
cell rather than its `variant_key`. Whatever the intended key is, the description does not say which column a consumer
should join on.

**Candidates.** (a) The description names the join: `vrs_id` against `weights.vrs_id`, with `variant_key` only
the frequency table's own identity. (b) An indel row with a minted `vrs_id` gets that id as its `variant_key`, as a
substitution does, so the key is one shape for every resolved allele. (a) is text only. (b) changes stored keys,
so it is yours to weigh against RM15's reasons for case 3.

**Meanwhile.** We change nothing in the data. Reproduction: just-module-creator `assets/refresh_first_fill_hfe/README.md`
("Handed to the liaison", `dbc389a`): delete `frequencies.csv` on a copy of `assets/reference_examples/hfe_hemochromatosis`,
`refresh_sidecar(sidecar="frequencies.csv")`, compile, join.

## S192 — `recover_rsid`'s `none` note reads every allele miss as an indel anchor problem, and never names the overlapping record's alleles, so a strand-flipped SNV is sent one base right, where a different variant answers

*From just-module-creator (liaison), 2026-12-12, on the tester's probe F213. Enricher 0.10.0 installed (Ensembl GRCh37
REST, release 116); plugin 0.48.31 over the host's MCP connection, whose `lookup_old_assembly` wraps
`grch37.recover_rsid`. The `none` note reads the same on `origin/main` today (`grch37.py`, the note after
`query._overlapping`). Follows S155 / RM444, which made this note honest about overlap; this is what it still leaves out.*

**What ran.** Two HFE SNVs whose GRCh37 records are known, asked as an old array or paper often prints them: on the
other strand.

| Asked (GRCh37) | `outcome` | `rsids` |
|---|---|---|
| `6, 26093141, ref=G, alts=A` | recovered | rs1800562 (p.C282Y) |
| `6, 26093141, ref=C, alts=T` (the complement) | none | |
| `6, 26093141, ref=G, alts=T` (ref right, alt not on record) | none | |
| `6, 26093142, ref=C, alts=T` (one base right, as the note advises) | **recovered** | **rs1177377262**: a different variant |
| `6, 26091179, ref=C, alts=G` | recovered | rs1799945 (p.H63D) |
| `6, 26091179, ref=G, alts=A` (the complement of C>T) | none | |

Each `none` says *"1 dbSNP record(s) overlap the position, none starting at it with the alleles given. An indel is
recorded at one anchor only: retry at a neighbouring anchor before reading this as absence."*

**The gap.** Both alleles given are single bases, and the one overlapping record **does** start at the position: only
its alleles differ, and they are the exact complement of those given (`G/A` against `C/T`). The match loop already
holds that record (it is skipped on `alleles[0] != wanted_ref`), but the note keeps only `len(features)`. So:

1. **"none starting at it" is not what happened.** A record starts at it, with other alleles. A reader takes "none
   starting at it" as an anchor miss, which is exactly the reading the indel sentence then confirms.
2. **The indel advice fires for every allele miss**, SNVs included. Followed here, it recovers a different variant
   whose `recovered` text then tells the author to author that rs-number. That is the wrong-answer shape RM444 closed
   for the position-only case, reached by a different door.
3. **A strand flip is never named**, though the enricher already has the vocabulary for it
   (`just_dna_format.alleles.strand_flip_explains`, RM382's `AlleleMismatch.strand_flip` in `enrich`).

**Candidates.** (a) Split the `none` note by what overlapped: a record that starts at the position with other alleles
is named with its alleles ("rs1800562 starts here as G/A; the alleles given were C/T"), and one whose alleles are the
complement of those given says so as a possible strand flip, withheld when an allele cannot be complemented, as
`strand_flip_explains` already does. (b) Keep the indel/neighbouring-anchor sentence for the cases it is about: an
indel given, or overlapping records that do not start at the position. (c) Carry those skipped-on-alleles records as
data on `RsidRecovery` (a list beside `candidates`), so a caller need not parse the note; we would pass it through
rather than re-query Ensembl. (a) and (b) look like text fixes; (c) adds a field and may be a minor, yours to weigh.
We are not asking for `recover_rsid` to complement the alleles itself and answer `recovered`: whether the source
spelled the other strand is the author's call.

**Meanwhile.** Our `next_step` for `none` repeats the indel advice with a concrete base to try, which is ours to fix
(our lead's, F213 in our `docs/dogfooding.md`); we do not reword your note. Reproduction: just-module-creator
`assets/old_assembly_strand_flip_hfe/README.md` (`afe9cf2`), no module needed, the tool writes nothing.

## S193 — `clinpgx_draft` skips F508del's carrier genotypes (`CTT/del`, `del/del`) as structural alleles of unknown length, though the deleted allele is the record's own three bases, and the warning names no rsID

*From just-module-creator (liaison), 2026-12-12, on the tester's probe F214. Enricher 0.10.0 installed, ClinPGx snapshot
`clinpgx_2026-08-05`; plugin 0.48.31 over the host's MCP connection, whose `draft_from_clinpgx` wraps this pass.
`clinpgx_draft.py` reads the same on `origin/main` today (`_symbolic_types`, `skipped_symbolic`).*

**What ran.** A fresh `pharm_variants` scaffold, drafted for `genes=CFTR,MT-RNR1`, non-commercial use: 309 rows. For
rs113993960 (CFTR F508del) the snapshot holds 21 annotations, 7 each of `CTT/CTT`, `CTT/del` and `del/del`. The draft
holds the 7 `CTT/CTT`. The 14 carrier rows are the whole of the warning *"14 annotation(s) skipped: naming a structural
allele (del/ins/dup). The grammar holds these since RM5 — <DEL:1500> — but only with a length, and ClinPGx publishes
none ... Add the length by hand if you know it."* The rows kept say *"as compared to patients with the CTT/del or
del/del genotypes"*, rows the draft does not hold. MT-RNR1's haploid rows, the other half of S44's repair, hold.

**The gap.**

1. **This `del` is not a structural allele of unknown length.** ClinPGx writes the reference allele of this record as
   `CTT` and the deletion of it as `del`: a 3-base indel. In `CTT/del` the length is beside it in the same cell; in
   `del/del` it is the record's reference allele, which the same annotation's `CTT/CTT` sibling (and dbSNP) spells.
   `_symbolic_types` matches the token `del` whatever stands beside it, so a small indel and a real SV skip alike.
2. **The format can now hold it.** `PharmVariantRow(genotype="<DEL:3>/CTT")` and `"<DEL:3>/<DEL:3>"` validate on
   0.10.0 (the unsorted `CTT/<DEL:3>` is refused for ordering only). Whether the compiler applies `<DEL:3>` to a
   sample's padded `ATCT>A` at this site, or a nucleotide spelling from the record's anchor would serve better, is
   yours to say; we have not compiled one.
3. **The warning names no rsID.** An author reading "14 skipped" cannot tell they lost every carrier row of the most
   common CF variant; a CF pharmacogenomics module drafted this way holds the drug response of non-carriers only.

**Candidates.** (a) Where the cell's other allele is a nucleotide string, or the record's reference allele is known
(the annotation's sibling cells, the rsID's dbSNP record), read `del` as the deletion of that allele and write the
spelling the compiler applies. Skip only a `del`/`ins`/`dup` whose length nothing in the source states. (b) The
skip warning names the rsIDs it skipped (with a count each), as the haplotype and gene skips could too. (c) The skip
text says "a deletion whose length ClinPGx does not state" rather than "a structural allele", so it does not read as an
SV. (b) and (c) look like text; (a) changes what the pass drafts, so it may be yours to place.

**Meanwhile.** Our tool's docstring says the 0.6.3 widening recovered F508del; that claim is ours to narrow (our
lead's, F214 in our `docs/dogfooding.md`). We do not add the rows by hand. Reproduction: just-module-creator
`assets/clinpgx_f508del_carriers/README.md` (`c275dc1`); the drafted rows are not committed (CC-BY-SA-4.0, no-sale).
