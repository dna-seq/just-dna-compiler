# Source survey for 0.16 — what is worth adding, measured (2026-12-27)

**Why this exists.** The maintainer, 2026-12-27, opening 0.16's interview: *"Do we have 0.16 planned? Survey
genomics/ancestry related DBs/models(via api) that are worth adding and propose"*. 0.16 had a scope file but no
theme: every item in it was residue from 0.15's reviews. This is the survey that answers the second half, run as
three contractor rounds over the three axes, each reading the real API and licence pages rather than recalling them.

**How to read a claim here.** Every outside fact is tagged **checked** (read at its source today, with the URL and
the quoted sentence), **reported** (a secondary page, or this repository's own earlier probe) or **unchecked**. The
pm re-ran by hand every claim a recommendation rests on; those are marked *(pm re-ran)*. Terms are three separate
facts — commercial use, redistribution of a derived snapshot, attribution — because a source can permit one and
forbid another, and a row that merges them cannot be acted on.

Nothing here is filed. The maintainer picks; items follow the pick.

---

## 1. What we already hold, so a reader does not re-propose it

Twenty-three cache lanes (`CACHE_LANES`), and four sources that are **not** lanes but are already consumed:

- **GenCC** and **ClinGen gene validity**, fetched live into `gene_validity.csv` (`gene_validity.py`,
  `VALIDITY_LANES`). GenCC aggregates nineteen submitters, **Orphanet and PanelApp among them**, so their
  gene–disease assertions already reach us. A direct PanelApp lane would be a worse-titled route to the same data:
  GenCC states CC0 and PanelApp's own site states no terms at all (**checked**).
- **ClinGen dosage sensitivity** → `gene_metrics.csv` (`clingen.py`).
- **ClinGen Allele Registry** (`clingen_allele.py`), behind the LitVar pass.
- **gnomAD's live GraphQL API** for allele frequencies. There is deliberately no offline frequency snapshot
  ([FAQ](../FAQ.md)).

**HPO stays refused** on the ground already recorded in `gene_validity.py`: its release declares a licence URL that
answers 404.

## 2. The recommendation, in order

| Rank | What | Cost | Why it wins |
|---|---|---|---|
| 1 | **gnomAD local ancestry + the 1000 Genomes sub-populations**, both already served by the API we call | one GraphQL field and a label rule; no lane, no bytes, no new terms | says what no row we hold can say |
| 2 | **AlphaMissense**, under RM23 | one lane, 613 MiB, CC BY 4.0 | the parked item's own gate is met, and its licence record is wrong |
| 3 | **EVA per-species rsID placements**, under RM683 part 2 | one lane in a shape we have | the only animal source whose terms clear outright |

Everything else is parked or refused below, each with its reason.

### 2.1 Rank 1 — gnomAD's two extra population axes *(pm re-ran, 2026-12-27 18:15 CET)*

`enricher/src/just_dna_enricher/gnomad.py` selects `joint { populations { … } }`, which is the ten global groups.
The same API serves two more axes on the `genome` leg, and our client asks for neither:

- **`local_ancestry_populations`** — five ancestry-deconvolved groups (`afr_african`, `afr_european`,
  `amr_african`, `amr_amerindigenous`, `amr_european`). The pm's own query on HbS (`11-5227002-T-A`) returns
  `afr_african` 1661/32516 beside `afr_european` 8/7930: within the same labelled group, 5.1 % on
  African-ancestry haplotypes and 0.1 % on European ones. A global `afr` row averages those two into a number true
  of neither.
- **`populations`** on the `genome` leg carries **276 ids**, among them the 26 1000 Genomes sub-populations
  (`1kg:esn`, `1kg:yri`, `1kg:jpt`, …) with their sex splits.

Both fill `frequencies.csv` **as it stands** — one row per (allele, ancestry group), `faf95` on its owning row.
Two things to settle before it is built, both measured:

- **The label.** `POPULATION_PATTERN` is `^[a-z0-9_]+$` (**checked**, `vocab.py:1230`), so `1kg:esn` is refused
  and `1kg_esn` passes. The local-ancestry ids pass unchanged.
- **The sex splits are a second axis.** `nfe_XX` was already refused once for folding two axes into one field
  (P5, the `state` anti-pattern), so `1kg:esn_XX` is dropped for the same reason, not kept.

### 2.2 The precondition nobody can skip — a second frequency producer collides with gnomAD *(pm re-ran)*

`FrequencyRow._KEY_FIELDS` is `("variant_key", "population")` (**checked**, `frequency.py:78`): **no `dataset`**.
So a second producer writing `eur` overwrites gnomAD's `eur` rather than sitting beside it, and the merge reports
nothing. `vocab.py:1180` already names "TOPMed, ALFA, and 1000G" as the anticipated second producers, so the
collision was foreseen and not closed.

Two ways out, and they are not equal:

1. **Prefix the label per source** (`alfa_eur`). No schema change; the vocabulary is open and the pattern allows
   it. But it makes the source part of the population's name, which is the overloading P5 forbids.
2. **Widen the key with `dataset`.** Additive and minor-legal, and `dataset` is already a column on the row. It
   reshapes a merge that every existing sidecar depends on, so it wants its own item and its own tests.

**The pm's reading:** this is a precondition for rank 1 too, because `1kg_esn` and a future ALFA `eur` are the same
question one step apart. It is one item, sized before either source lands, and candidate 2 is the honest one.

### 2.3 Rank 2 — AlphaMissense, and RM23's licence record is wrong *(pm re-ran at Zenodo)*

[RM23](../ROADMAP.md) (predictor scores as a long-form `predictions.csv`) is parked on two gates: an **acquisition
measurement** and a **per-transcript grain decision**. The survey met the first for every source but the one RM23
names, and found the entry's licence sentence stale:

- **AlphaMissense predictions are CC BY 4.0** — Zenodo record 10813168's `metadata.license` reads `cc-by-4.0`
  (**checked, pm re-ran**). RM23 records CC BY-NC-SA, which is the superseded 2023 deposit. Commercial use and a
  derived snapshot are both permitted, attribution required. Measured: canonical hg38 **613 MiB**, isoform file
  **1.1 GiB** beside it, no auth, GRCh38 native.
- **Pangolin's precomputed splice scores are CC BY 4.0** too (Zenodo 15649338, **12.1 GiB**, hg38, **pm re-ran**),
  and its model is GPL-3.0. RM23's sentence lumps Pangolin with SpliceAI as non-commercial; only SpliceAI is.
  Carry the caveat that the depositors are not Pangolin's authors.
- **There is no GERP track at UCSC for GRCh38** (**checked**), only hg19. RM23 says otherwise.

The lead was told (655530461); the entry's content is its own to correct.

**On the grain, what the survey can and cannot settle.** The sources split four ways: per base and
allele-independent (phyloP, phastCons), per variant with a transcript *list* (REVEL, CADD), per (variant, gene)
(SpliceAI, Pangolin), per isoform (AlphaMissense's second file, ESM-1b, dbNSFP). So `transcript` must be optional
and nullable, and `score_kind` has to carry the grain rather than only the metric. RM236's one-canonical-transcript
choice is reachable for every source except the protein-keyed ones. **That remains the maintainer's decision**; the
survey narrows it, it does not make it.

### 2.4 Rank 3 — EVA, inside RM683 part 2 *(pm re-ran the file)*

RM683 part 2 is already in 0.16 and its residual (1) names exactly this probe: OMIA, EVA's files, MGI and Animal
QTLdb. [D38](../DECISIONS.md) narrows it — this repository **wraps** animal sources and builds none.

- **EVA RS releases**, per species and per assembly. Dog's `ROS_Cfam_1.0` is an `ASSEMBLIES` key we already name;
  release 10's current-ids VCF is **749 MB**, last modified 2026-11-27 (**checked, pm re-ran: HTTP 200**). Its
  merged and deprecated id files are a per-species analogue of the `dbsnp_history` lane. It fills
  `resolution.csv`, which a species-aware pass already writes.
- **Terms clear**: "all data archived at the EVA is open access … there are no restrictions as to who can access
  the data or how such data is reused" (**checked**). Attribution unstated. The API documents its own rate limit,
  5 requests a second.
- **One caution:** EVA is a deposition archive, so a *submitted study's* data carries its submitter's conditions.
  A host's terms are not its contents' terms.
- **The FTP host answers on http only**; https is refused on port 443. A fetcher that assumes https fails here.

**OMIA** (the nearest thing to an animal ClinVar, 198 MB SQL dump, **checked**) states no licence at all — only
"freely available … we request that any resources or publications … cite OMIA", and it asks that users *discuss
co-authorship* before relying on the dump. That is not terms. `@no-named-licence` applies: it warns, it never
gates, and a snapshot of it should not be published without asking the curators.

## 3. Worth adding later, with what each waits on

| Source | What it adds | Waits on |
|---|---|---|
| **ClinVar's oncogenicity axis** | `VALID_CLIN_SIG` has thirteen members and none is `oncogenic` (**checked**), so an axis of a file we already fetch is dropped | nothing but a decision: additive, minor-legal, no new source and no new terms |
| **ALFA** (NCBI) | the only large cohort independent of gnomAD with a free public API, 12 populations | its terms are a pointer to two unread documents; and its 18 GiB bulk VCF mixes GRCh38, GRCh37 and transcript accessions in one file, so a builder must score each accession (`@accession-version-names-no-build`) |
| **MaveDB** | measured functional assays, free REST, and per-record machine-readable CC0 / CC BY / CC BY-SA | it is measured data, not annotation of the kind we carry, and it is protein-keyed |
| **ClinGen's per-variant VCEP curations**, **Orphadata Science's prevalence products** | real remainders beyond what GenCC relays | a table each; neither fits one we have |
| **jMorp / ToMMo 61KJPN** | 61,000 Japanese genomes, roughly ten times gnomAD's `eas` depth | a fetch route: the site is a single-page app and no API was found |

## 4. Refused, with the reason, so nobody re-raises them

- **COSMIC** — commercial use licensed separately, redistribution barred, and training AI models on it barred
  (**checked**, clauses 2.2.1, 4.6, 4.7).
- **dbNSFP** — CC BY-NC-ND. The **ND** forbids exactly the derived snapshot our lanes are made of (**checked**).
- **TOPMed BRAVO** — "You will not attempt to download any dataset in bulk" and "You will not share data from this
  site with others" (**checked**).
- **SpliceAI's precomputed files** — non-commercial and behind a BaseSpace account. RM23's masked-vs-raw size
  question **could not be measured** without accepting Illumina's terms, and was not.
- **PrimateAI-3D** — a signed academic agreement.
- **CADD** — non-commercial only, and 81.5 GiB measured.
- **MyVariant.info** — its own page disclaims granting any licence while serving NC-ND content. A row through it
  could never state its terms honestly (`@a-hosts-terms-are-not-its-contents-terms`).
- **HGDP's 54 populations** — the prize of this survey, and unreachable: the files are genotype-bearing, 280 GB for
  chromosome 1 alone, and the alternative is a Hail table. The honest route is to ask gnomAD to serve `hgdp:*` on
  the API as it serves `1kg:*`.
- **1000 Genomes bulk** — redundant: its 26 populations arrive through rank 1, and its AFs through the Ensembl lane.
- **GME Variome** — its published URL serves a not-found page.
- **YFull** — a commercial service, no licence, no download route.

**Could not be cleared, which is not the same as refused:** OMIM and DECIPHER refuse automated clients on every
terms page (403), GenomeAsia and Iranome timed out twice each, ISOGG answered 403. Each would need a browser or a
letter; none should be adopted on recall.

## 5. Haplogroups are a separate decision

We have **no haplogroup table** (**checked**: the only mentions are `binning.py`'s warning that non-rCRS mtDNA
coordinates yield "a confidently-wrong haplogroup", and `ROADMAP.md`'s refusal of genoset-of-genoset nesting as a
third grammar). A haplogroup definition is a set of (position, allele) calls naming a clade in a tree with
parent/child nesting — a new authored table at full charter cost, or a derived sidecar at half.

The only credible open-ish definition set, **PhyloTree**, has been frozen at Build 17 since 2016 and states no
licence (**checked**; attribution required by citation). ISOGG's tree refused our client. So the table would be
built against a decade-old source.

**The pm's reading:** this is where the maintainer's "ancestry" lands if they meant haplogroups rather than
reference frequencies, and it is the one candidate here that is a schema decision rather than a lane. It is not
recommended for 0.16 without their word.

## 6. What this survey did not do

- It did not read the dbGaP frequency terms behind ALFA, the two documents OMIM and DECIPHER serve only to
  browsers, or SweFreq's per-dataset agreement.
- It did not measure SpliceAI's masked and raw files, RM23's literal gate, because that needs an Illumina account.
- It did not resolve **REVEL's contradiction**: its project page says non-commercial, its Zenodo deposit says ODbL,
  which permits commercial use. Both are the same authors on the same data. That needs an email, not a judgement.
