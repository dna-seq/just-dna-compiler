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

## S251 — a multi-class model fitted one-versus-rest has no link, and a published model has no call floor and no per-class accuracy

*Taken from three comments on [dna-seq/just-dna-compiler#55](https://github.com/dna-seq/just-dna-compiler/issues/55) (S198, RM542), 2026-12-23, by antonkulaga for just-dna-curation; their bodies verbatim below.*

*Comment by antonkulaga, 2026-12-23T10:55:10Z:*

**This looks delivered, and we have just built against it. Posting what we verified in case the issue can close, and one question that decides whether it is complete.**

Read today against the installed 0.12.3, and again against 0.13.0:

- `just_dna_format.scoring` carries `ModelTermRow` and `ScoreReferenceRow`.
- The compiler reads `model_terms.csv` and `score_references.csv` as first-class spec tables, beside variants, studies and the pgx tables.
- `ModelTermRow.phenotype` is documented as "Outcome class for this coefficient. Empty for an identity model", which is the per-outcome shape this asked for.
- The intercept has a home: `covariate` is documented as "Use constant for the intercept".
- `VALID_LINKS` holds exactly `identity` and `multinomial_logit`.

So the two logistic equations this issue described can be stated, and an additive-only reading is no longer forced. Thank you — that is exactly the shape asked for.

**What we cannot yet tell, and it is a real question rather than a nicety.** We went after the published coefficients this morning and hit something the issue did not anticipate. For the skin model, the development paper (Walsh et al. 2017, Human Genetics, PMID 28500464, open access) prints the full 36-SNP beta table and the per-class AUCs, but **prints no intercepts at all**. Its text says the intercept and betas were derived from 1,423 individuals; Table 2 carries only betas, and neither electronic supplement mentions an intercept anywhere. Its table footnote also states the fits are five one-versus-rest binomial models rather than one multinomial parameterisation against a reference class.

That raises a question for the format rather than for us:

- Does `multinomial_logit` mean one multinomial fit against a reference class, or does it also cover a set of one-versus-rest binomial fits presented together? Those produce different probabilities from the same coefficients, and a consumer that assumes the wrong one is wrong silently.
- Where a published model gives weights but no intercept, is a model row set refused, or carried as weights-only with the probability undefined? Refusing is what we would expect from the rest of this toolchain, and we would rather be refused than ship a model a consumer evaluates with an invented constant.

We are not asking you to find the intercepts; that is our problem and may end in a library request. We are asking what the format intends in both cases, so we do not encode an assumption.

Our own side is now tracked: `curate` can neither write nor check either table yet, and our documentation describes neither. That is ours and it is planned.


*Comment by antonkulaga, 2026-12-23T11:19:51Z:*

Following my question above, I can now make the first half of it precise rather than open-ended, having read `MetaRow.versus`.

`versus` is documented as "Reference class label for this `multinomial_logit` equation. Empty on the reference class." That expresses one-versus-**reference**: each equation is fitted against one named class, and the reference class carries no equation. It is the usual multinomial parameterisation and it is exactly right for IrisPlex, whose two equations are blue versus brown and intermediate versus brown.

The skin model is not that shape. Walsh 2017's Table 2 carries this footnote:

> Each group is measured as Very Pale versus the rest, Pale versus the rest, Intermediate versus the rest, Dark versus the rest, and Dark-Black versus the rest.

Five one-versus-**rest** binomial fits, presented together. There is no reference class: every class has its own equation, and "the rest" is a different set for each one. The same betas evaluated as one-versus-reference give different probabilities from the same betas evaluated as one-versus-rest, and nothing in the row would tell a consumer which was meant.

So the concrete question is whether `versus` is intended to carry a literal label such as `rest`, whether `multinomial_logit` is meant to cover both shapes, or whether a one-versus-rest ensemble needs a link of its own. We would rather encode nothing than encode a guess, so we are holding off writing the table until this is settled.

Our own checker now refuses a model whose outcome class has coefficients and no intercept, which is separately the state this model is in.


*Comment by antonkulaga, 2026-12-23T11:44:10Z:*

Two more fields a published model needs that this issue did not ask for, found while the report side was built against the format this morning. Both are small, and the first one has a reader-safety argument behind it.

**A minimum probability below which a consumer must not name an outcome.**

IrisPlex's authors withhold a call below 0.7, and that threshold is part of the model rather than a consumer's preference — it is where the authors say the model does not know. The format carries no field for it, so a consumer reading our model has two choices: always name the largest outcome, or invent a threshold of its own.

A consumer on our side proposed the first, in good faith, with a softening sentence under 0.5. That turns "the model declines to say" into "the model says", and a reader cannot tell the two apart: a 0.45 blue beside a 0.40 intermediate is not a blue-eyed person, it is a person this model cannot call. The threshold is published, it is per model, and without a field for it every consumer re-decides it privately and differently.

Suggested shape: one optional number on the model's `meta.csv` row, say `call_floor`, in [0, 1], with the meaning that a consumer must not name an outcome whose probability is below it. Empty meaning no floor keeps every existing model valid.

**Accuracy per outcome class.**

A model's published accuracy is what tells a reader how much to trust the call, and it varies sharply between classes — the skin model's own AUCs run from 0.72 for pale to 0.97 for dark-black over the same 36 variants. There is no field for it, so today it reaches a reader only as prose in a README that a consumer has to parse. We have been bitten by exactly that with heritability, which is why it is now a table on our side and a request on the plugin's repository.

`ScoreReferenceRow` already carries a published statistic per model with its citation, so this may be nothing more than widening `statistic` beyond `mean`, `sd` and `quantile` to admit an accuracy measure with its class. That would be our preference over a new table, if it fits.

Neither blocks us: we cannot author a model at all until the intercept question above is settled. Raising them now so they can be considered together rather than one at a time.


