# VCF 4.5 phasing against the schema: what "in trans" has to read

**Research doc, 2026-12-23, by the pm.** The person asked for a survey of the latest VCF spec for anything we lack on
phasing, beside 0.14's `phase` column ([PROPOSAL_0_14](../proposals/PROPOSAL_0_14.md) § 7).

**What this adds to the two audits.** [VCF_4_5_AUDIT](VCF_4_5_AUDIT.md) read the whole of `VCFv4.5.tex` at `hts-specs`
`510c107` (2026-08-11), which is still `master`'s head today, with no 4.6 file on it. It is not repeated here. On
phasing it says "unchanged" twice (its rows 8c and 8d), because until 0.14 nothing in the format asked a consumer to
combine phase across sites. The `phase` column does. So this page reads only the phasing text: § 1.6.2 (`GT`, `PQ`, `PS`,
`PSL`, `PSO`, `PSQ`), § 5.7 and the BCF `GT` table.

## 1. What the spec says

| Notation | What it states | The trap |
|---|---|---|
| `PS`, one integer per genotype | phased genotypes on one chromosome with one `PS` are one set; the slot (first, second) names the copy inside it | with no `PS`, *all* phased genotypes "are assumed to belong to the same phased set" |
| `PSL`, one name per allele value | the name **is** the haplotype. It is shared across records, even across chromosomes | "it isn't connected to any specific haplotype" is said of `PS` only: under `PSL` the slot means nothing |
| `GT` as prefix notation | each allele has its own indicator, so `/0/0\|1` phases one allele of three. A missing first indicator is `/` if any other is `/`, else `\|` | `\|0/1` holds a pipe, and its `1` is unphased |
| haploid `GT` | `1` alone is implicitly phased | a hemizygote is not "unphased" |
| `PSO` | the order of the variants along a rebuilt chromosome, needed when a duplication is in the set | two hits on one haplotype may sit on two *copies of a duplicated region* |
| `PQ`, `PSQ` | phasing quality | the spec reserves `PQ` and says it has not defined the measure |

A sample genotype never carries both `PS` and `PSL`, and the two "are not interoperable".

## 2. What our plan said, run against it

PROPOSAL_0_14 § 7 read: true for "opposite copies in one phase block", unknown for "two separate phase blocks". That is a
description of `PS`. A throwaway reader of that wording (slot is the copy, a pipe means phased, the `PS` or `PSL` value
is the block) was run beside a second one on 17 small cases built from the spec's rules, each with its answer written first.

| Reader | Wrong, of 17 |
|---|---|
| slot and block, as § 7 reads | **5** |
| haplotype names, below | 0 |

The five are not all harmless:

- **Cis read as trans** (`PSL`, `1|2` with `A,B`, then `0|1` with `B,A`): both hits carry the name `A`, and the slots differ.
- **Unknown read as trans** (`|0/1`): the hit's own allele is unphased.
- **Three copies, twice:** `/0/0|1` answered false and `0|0|1` with `0|1|0` answered true. With a third copy intact, "no
  working copy is left" does not follow, so the answer is unknown.
- **Haploid, two hits:** answered unknown. One copy cannot hold two hits in trans, so it is false.

**The rule that passes.** Give every phased allele value a haplotype name: under `PSL` its own name; under `PS` the tuple
(chromosome, `PS` or none, slot). An unphased value has none. Then:

1. the same name on both hits: the same copy;
2. two names seen on the two slots of one diploid record: opposite copies;
3. anything else: unknown;
4. one variant on both alleles of a diploid genotype: true, phased or not;
5. every site haploid: false; any other ploidy than two: unknown.

It needs no knowledge of which notation was used, so a source outside the spec (Complete Genomics' `hapLink`, one id per
haplotype) is read by naming its haplotypes.

The format suite runs all 17 cases under the names below in `schema/tests/test_meta_phase.py`.
It supplies the parsed allele values to `in_trans`. The extra cases reconstructed for RM28
are outside the score above. If the table shows `\|`, read it as `|`. The backslash escapes
the Markdown column separator and is not part of the genotype.

### The 17 cases

Added 2026-12-24 from the probe's own script (RM663). Each case is two records, or three where stated, the hit being allele `1` at
every one; records are split by `;`, and one written without `PS` or `PSL` carried neither. `in_trans` as it stands on `0.14`
(f681d06f) answers all 17 as written.

| Case | Genotypes | Answer |
|---|---|---|
| PS, opposite slots | `0\|1 PS=10; 1\|0 PS=10` | true |
| PS, same slot | `0\|1 PS=10; 0\|1 PS=10` | false |
| PS, two blocks | `0\|1 PS=10; 1\|0 PS=90` | unknown |
| pipe, no PS at all (one set) | `0\|1; 1\|0` | true |
| one with PS, one without | `0\|1 PS=10; 1\|0` | unknown |
| one hit's site hom, unphased | `1/1; 0/0` | true |
| unphased | `0/1; 0/1` | unknown |
| PSL same name, other slots: CIS | `1\|2 PSL=A,B; 0\|1 PSL=B,A` | false |
| PSL two names shown opposite, same slot: TRANS | `1\|2 PSL=A,B; 0\|1 PSL=A,B; 1\|0 PSL=B,A` | true |
| PSL, unlinked names | `0\|1 PSL=.,A; 1\|0 PSL=C,.` | unknown |
| half phased \|0/1: hit unphased | `\|0/1 PS=10; 1\|0 PS=10` | unknown |
| prefix \|0\|1 | `\|0\|1 PS=10; \|1\|0 PS=10` | true |
| three copies, dup | `/0/0\|1 PS=10; /0/0\|1 PS=10` | unknown |
| three copies, two marked | `0\|0\|1 PS=10; 0\|1\|0 PS=10` | unknown |
| haploid X, one hit | `1; 0` | false |
| haploid X, two hits: one copy | `1; 1` | false |
| no-call second site | `0\|1 PS=10; ./.` | unknown |

## 3. Findings

**A. § 7's reading rule is replaced by § 2's (0.14, the `meta.csv` lane).** The rule becomes a pure function in the
format, over calls the consumer has already parsed. The format reads no VCF.

**B. The star-allele half has the same hole, and it is published.** `diplotype_phase_ambiguous` tells a consumer "a
phased consumer resolves it". It does so only when the sites that tell the two pairs apart lie in **one** phase set. A
read-backed caller breaks long genes into several, and then the calls are phased and the pair is still undecided.
CONSUMING.md says nothing on phase at all, and USE_CASES.md § 1c says "No gap" on the strength of `A|G`, which
[RM63](../proposals/PROPOSAL_0_6.md) had already shown names no homolog. Filed as RM649.

**C. RM266 is the item the person remembered.** The compiler works out which diplotype pairs only phase can separate, then
publishes at most three in a warning. A consumer applying B needs the whole list. Its unpark condition (a scope the
maintainer highlights touches it) is met.

**D. X, Y and MT.** On the X outside the pseudo-autosomal regions, a man with one hit has no working copy, and "in trans"
is truthfully false for him. A module must state the hemizygous case as its own row. On Y (same exception) and MT there is no
second homolog, so a `phase` row there can never be true and is refused.

## 4. Checked, and not a finding

- **A phasing-quality floor.** The spec has not defined `PQ`'s measure, so a module cannot state a threshold. Where phase
  came from (reads, family, statistics) is the consumer's to report: statistical phasing is weakest on rare variants, which are
  what a recessive rule counts.
- **`PSO`.** It orders variants on a rebuilt chromosome. Rule 5's ploidy guard already withholds there.
- **An authored `A|G`** (RM63). Unchanged. No reference example has one.
- **Partly phased or polyploid *authored* genotypes** (RM67). Unchanged: that refuses what an author writes. Rules 2 and
  5 are about what a consumer *reads*, where the notation is legal.
- **Base modifications per haplotype** (`M5mC`, `Number=M`, whose order follows `GT` and its phasing). RM318 holds haplotype
  methylation, and records that no PacBio tool writes this field.
- **Local alleles** (`LAA`). `GT` keeps global allele numbers, so nothing moves.

## 5. Real files

**Run 2026-12-23 on the local PGP-HMS copy** (consented, CC0; counts only, no genotype or position kept). The first 3,000
records of 199 VCFs were read for phase notation, three of them timing out. Twelve files carry a phased heterozygote, and both
readers of § 2 then ran over the first 350,000 to 3.5 million records of each.

| | Read-backed (`PS`) | Statistical (a pipe, no `PS`) |
|---|---|---|
| Files | 7: DRAGEN 6, GATK HaplotypeCaller 1 | 5: Genes for Good 3, Minimac3 imputation 2 |
| Phased heterozygotes | 9 to 14 % | all |
| Block length, median / 99th percentile | 8 to 10 / 65 to 108 bases | one set per chromosome |
| Two neighbouring heterozygotes answered | about 4 to 7 % | all |
| Two heterozygotes up to 30,000 bases apart answered | **under 0.1 %** | all |

- **The two readers never disagreed** on these files, over about 3.6 million pairs. The notations that split them (`PSL`,
  partly phased, more than two copies) occur in none, so § 2's 17 cases remain their only test.
- **On short-read phasing, "in trans" is almost always unknown.** A block spans one read pair, and two hits in a gene are
  usually thousands of bases apart. The exception is one variant on both copies, which needs no phase. The condition pays
  off on long-read, family or statistical phasing. A consumer should say "your file cannot tell" there, never "no".
- **Statistical phasing always answers**, which is not the same as being right: see the first line of § 4.
- **Nine more files hold phase only in GATK's own `PGT` and `PID`**, with `GT` unphased. Read by `GT` they answer
  unknown, which is safe. Mapping those keys to haplotype names is the consumer's choice.

**Elsewhere, from just-vcf's records, not re-read here:** Complete Genomics files name each haplotype by `hapLink`, and one
genome gave 25,696 sets of two ids each. **Still untested:** a long-read phased file, since this collection has none. The
upstream's own `PSL`/`PSO`/`PSQ` test file is an open pull request (`hts-specs` #874), a good fixture once merged.
