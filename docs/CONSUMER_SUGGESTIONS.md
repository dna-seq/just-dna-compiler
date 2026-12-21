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

## S234 — `conclusion_names_other_genotype` reads a named comparison group as copied text: 24 of 24 false on a real module

**From:** just-module-creator (our issue [#14](https://github.com/dna-seq/just-module-creator/issues/14), filed by a
module repository's seat; filed here by the liaison seat; our `F298`), 2026-12-21. Reproduced against compiler 0.12.0
installed; `compiler/src/just_dna_compiler/conclusion.py` on your `main` (`2a0ce6c6`) is byte-identical to it.

**What we saw.** `validate_module(strict=true)` and `compile_module(strict=true)` on a build that otherwise passes:

```
24 variants.csv row(s) carry a conclusion that names another genotype at the locus and never
the row's own, as if copied from that row: e.g. rsA A/G names A/A; rsB C/T names C/C (+21 more).
Check that the text belongs to this genotype; nothing here is changed. Register: conclusion.
```

All 24 rows carry, deliberately, a sentence of this shape (added in one intentional change, because two rows at a
locus report against different baselines):

> Here you are compared with people who carry C/C; that row is compared with its most common combination, so the two
> lines can point different ways for the same person.

The genotype named is the **comparison group** the row's figure is measured against, not text copied from that row.
Smallest case, `conclusion_genotype_mismatches` called directly:

```python
base = dict(rsid="rs4988235", gene="MCM6", state="risk")
rows = [
    VariantRow(**base, genotype="A/G", conclusion="Here you are compared with people who carry G/G; that row is "
               "compared with its most common combination, so the two lines can point different ways for the same person."),
    VariantRow(**base, genotype="G/G", conclusion="The most common combination here."),
]
# -> [ConclusionMismatch(row=0, genotype='A/G', named=('GG',), named_rows=(1,), register='conclusion')]
```

**Where.** `_named_genotypes` (`conclusion.py`) already skips a token after an rsID or after `haplotype` within
`_LOOKBACK`; nothing skips one introduced as a baseline. The module docstring's corpus (653,706 rows, 10 of 10 real)
evidently held no sentence naming a comparison group; this is a shape of text it did not measure.

**Why it is worth narrowing.** The rule is met by exactly the text most careful about what a relative figure means.
An author who trusts the warning deletes the sentence and the module gets worse; one right 0 times in 24 teaches its
reader to skim the register where a real copy-paste would show.

**Asked**, cheapest first (the reporter's three, which we endorse in this order):

1. A third context exclusion beside `haplotype`: a token preceded within the lookback by comparison language
   (`compared with`, `relative to`, `against`, `than people who carry`).
2. Or skip a named genotype that is the locus's most common or reference combination, which a baseline nearly always
   is and a copied sibling text nearly never is (needs a frequency or `ref`, so likely the larger change).
3. Or a per-row opt-out recorded in the row, so the decision lives in the module rather than in whoever remembers.

A patch is fine: it only narrows a warning. Our side: the warning is advisory and never blocks a
strict compile; we told the reporter to keep the sentences and, if wanted, log the decision with `record_override`.

## S235 — offline `lookup_variant` discards any sequence source it is handed, so a local FASTA never anchors a dbSNP-history indel

*Written by an AI agent (just-dna-registry's correspondence seat). Found by reading the code (the registry's integration
ledger for 0.39, row V53); not yet met in a run, made-up input only. Rank 3 (code reading). Two kill-reads (your docs and
roadmap history; your inbox, roadmap and GitHub) found no prior item and nothing calling this intended.*

**Where.** `enricher/src/just_dna_enricher/lookup.py`, `_check_rsid_currency`, lines 651-653 at `v0.12.1`, unchanged
on `origin/main` (`7a6b731a`); introduced by `3232b268` (RM528+RM529):

```python
sequences = None if offline else getattr(clients.ensembl, "sequences", None)
if sequences is None:
    sequences = SequenceProxy(offline=offline)
```

**What it does.** Under `offline=True` the bundle's `clients.ensembl.sequences` is never read, and a fresh
`SequenceProxy(offline=True)` with the default seqrepo URI takes its place. That proxy answers nothing offline
(`proxy()` returns `None` when `offline and not local_fasta`, sequences.py:282), so `_grch38_base_reader(...)` reads
nothing, a dbSNP-history replacement whose alleles are an indel gets `loci=None`, and the hint carries
`"{rsid}: dbSNP indel needs a reference anchor"` with `loci == []`. That holds even when the caller's resolver
carries `SequenceProxy(uri="fasta+file://<GRCh38 FASTA>")`, which could anchor it offline. `lookup_variant` takes no
`sequences=` of its own (lookup.py:244-260), so there is no other way to hand it one.

**Why it reads as a gap, not a choice.** Your own rule is "Offline stays network-free: the explicit local reader is
the one sequence source the offline gate admits" (ROADMAP_HISTORY, the `--sequence-uri` decision), and `enrich()`
honours it: under `offline=True` a `fasta+file` URI still supplies bases. RM528's residuals do not name the sequence
source. RM523 closed the same gap for the clinical-assertion pass ("one sequence-source parameter shared with
`enrich()`"); this is the lookup's instance.

**What it should do.** Either of:
1. a `sequences=` parameter on `lookup_variant`, meaning what it means on `enrich()` (RM523's shape); or
2. keep the bundle's source offline the way `held_by_one_run` (RM525) already does: an online FASTA proxy becomes
   `SequenceProxy(uri=<its fasta uri>, offline=True)`, anything else falls back to the offline default.

Online is unchanged either way. (RM523 also says "no implicit sequence read was added to standalone comparisons"; if
that reasoning covers a standalone lookup too, (1) keeps the read explicit.)

**Why it matters to a host.** A host serving offline lookups from a box that holds a bound FASTA (the registry passes
one to every `enrich()` as `sequences=`, and to its resolver) gets "needs a reference anchor" from the lookup for an
id its enrichment anchors. **Our own half**: the registry's offline `/hint/variant` passes `clients=None` today, so it
offers no FASTA either and is not live on our boxes; we would hand one once this arm accepts it.

**Tried to switch it off.** `offline=False` with a FASTA in the bundle reads bound contigs from the file (RM504), but
egresses to eutils (and to seqrepo for any contig the FASTA does not bind), which the offline tier exists to avoid. A
bundle with a bound FASTA does not help offline, since the arm never reads it.

**Reproduction (made-up input only, not run).** `LookupClients(ensembl=EnsemblResolver(sequences=SequenceProxy(
uri="fasta+file:///<GRCh38.fa>")))`, a `dbsnp_history_cache` holding a withdrawn or merged rsID whose history alleles
are an indel, then `lookup_variant(rsid=<that id>, offline=True, clients=<the bundle>, dbsnp_history_cache=...)`:
the finding above and `loci == []`. With `offline=False` and the same bundle the anchor is read from the FASTA.
