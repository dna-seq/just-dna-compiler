# Do the deletion thresholds hold for duplications, inversions and insertions?

The pm's measurement trial for [RM752](../ROADMAP.md), run 2026-12-28. `sv_extents`' numbers (match at a reciprocal
overlap of 0.7, unknown from 0.5) were measured on seven deletions (PROPOSAL_0_14_PT2 § 9). Duplications and inversions
took them over unmeasured, and insertions took truvari's 500 bases and 0.7 size similarity.

| Kind | Verdict | Rests on |
|---|---|---|
| duplication | **0.7 does not hold; 0.6 does**, tested on chromosomes the hypothesis had not seen | 6,967 common duplications on ten chromosomes, 20,256 published extents |
| inversion | **holds** | thin: 43 common inversions genome-wide, 419 extents |
| insertion | **holds** | 393 common insertions on chr21 and chr22 |

**What a miss costs.** Every extent counted here overlaps by at least 0.5, so a duplication that misses 0.7 is answered
*unknown*, never a wrong "no".

## Method and criterion

Two questions per kind, each against the deletion result on the same instrument, since no share here is a recall:

- **Accepted (A):** of the distinct published extents of the same type (dbVar's per-call VCF, GRCh38, 2026-09-02)
  that overlap a common gnomAD v4.1 event (PASS, allele frequency at least 1 %) by at least half, the share the rule accepts.
- **Confused (B):** the share of those common events that match a *different* common event under the rule.

Fixed before any result: a kind holds if A at 0.7 is no more than 10 points below the deletions' and B no more than 10
points above. For insertions, truvari's pair holds unless another pair keeps at least 95 % of what it accepts and cuts B
by a third. Fixed after the first round and before the second: 0.6 for duplications is supported only if, on the odd
chromosomes 1 to 19, 0.7 fails again and 0.6 passes both arms.

§ 9 reproduces exactly first (1,802 extents; 126, 876, 1,163 and 1,472 accepted), so the instrument is the same one.

## Deletions against duplications

| Set | Rule | A, deletions | A, duplications | B, deletions | B, duplications |
|---|---|---|---|---|---|
| chr21, chr22 (first round) | 0.7 | 65.1 % | 48.2 % | 6.7 % | 8.5 % |
| chr21, chr22 | 0.6 | 80.7 % | 74.6 % | 9.2 % | 11.5 % |
| **odd chromosomes 1–19 (held out)** | 0.7 | **70.7 %** | **51.9 %** | 8.6 % | 9.3 % |
| **odd chromosomes 1–19** | 0.6 | 84.9 % | **73.0 %** | 11.4 % | **12.6 %** |

On the held-out set the gap at 0.7 is 18.8 points (bootstrap over events, 95 %: 15.7 to 21.8), and duplications at 0.6 sit
level with deletions at 0.7 (0.3 to 4.5 points above).

**The shortfall is in duplications of 1 kb and over** (45.5 % at 0.7, against 70.5 %). From 50 to 999 bases 0.7 already
passes (68.1 % against 70.8 %), and there 0.6 raises the confused share from 8.0 % to 10.8 %. A threshold by size would
save that, at the price of a second number and a step at 1 kb.

## Inversions and insertions

- **Inversions:** 88.8 % accepted at 0.7, 2 of 43 confused. dbVar states no length for an inversion; END gives it.
- **Insertions:** truvari's pair accepts 33.9 % of the 8,637 extents within 2,000 bases, whatever their size, and confuses 26
  of 393. The nearest rival, 200 bases with 0.7, keeps 92.9 % and confuses 20, so neither half of its test is met.

## What the round found besides

1. **"Truvari accepts 7 %" is partly the instrument.** Ensembl's endpoint returns dbVar *regions* of every type. On calls of
   the same type at the same seven loci truvari accepts 23 % and 0.7 accepts 73 %. The choice of 0.7 stands; the 7 % quoted in
   `sv_extents.py`, SCHEMAS.md and the proposal overstates the gap.
2. **Many common duplications are published as insertions.** Of 827 on chr21 and chr22, 475 have no published duplication
   extent, and at 310 of those an insertion of similar size lies there. `DUP` against `INS` is unknown under the rule
   whatever the overlap number is.

## What it does not show

gnomAD is a merged callset, not one person's file. Some "different" pairs are one event called twice. gnomAD shares samples with
other studies (1000 Genomes at least), so not every extent is independent; the first round leaves gnomAD's own two studies
out, the held-out round does not (on chr21 and chr22 that moves no share by more than a point). The readings of 0.7 and 0.5
where an extent row states only one range were not measured.

**What was checked twice.** A subagent ran the first round. The pm recomputed it with separate code from dbVar's merged
file: deletions 65.7 %, duplications 48.6 %, the same confused counts exactly.
Inversions, recounted genome-wide from the merged file: `INV events 43 with 42 extents 409 at .7 362 0.8850855745721271 B 2` (B is the count confused). For insertions the merged file states fewer lengths (6,203 extents
against 8,801 per study, not traced); there 200 bases keeps 95.6 % and still cuts the confused only from 26 to 20, so the verdict is the same.

## Terms, for fixtures

- **gnomAD** (`terms.md`, read 2026-12-28): CC0, attribution requested. The sentence names the exomes and genomes, and does not
  name the structural-variant callset.
- **dbVar** (NCBI's policies page, read 2026-12-28): NCBI places no restrictions of its own and takes no data whose submitter asked for
  any; a submitter may still claim rights. The studies' metadata states no licence, and their papers were not read.

A fixture is a position, an end and a type: facts, attributed to their accession.

| Kind | gnomAD event (`gnomAD-SV_v3_…`) | A published extent that matches | One that does not reach 0.7 |
|---|---|---|---|
| DUP | `DUP_chr22_4f00171d`, 20354742–20362067 | 20354648–20361718 (nstd256) | 20355100–20359708 (nstd256) |
| INV | `INV_chr14_7d152e48`, 65375819–65376644 | 65375816–65376655 (nstd256) | 65375858–65376416 (nstd162) |
| INS | `INS_chr22_815307c7`, at 37529107, 598 bases | 37529116, 596 bases (nssv14395746) | 37529139, 298 bases (nssv14655611) |

The seven deletions, as gnomAD calls them: LCE3B/C chr1 152583066–152615264; GSTM1 chr1 109687618–109711972; UGT2B17 chr4
68508085–68625398; APOBEC3B chr22 38962359–38992384; IRGM chr5 150823449–150843701; NEGR1 chr1 72300641–72346156; HBA chr16
172000–177475. Every span is written as VCF POS and END.
