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
