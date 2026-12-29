**Where it stands** (2026-12-29, 02:15). **0.15.3 is on PyPI**, all three packages: ten small fixes. Next is 0.16, the next
feature release. Its build starts now; the lead expects its last planned piece about 2027-01-03.

**Results**
- ✅ 0.15.1 fixed a wrong answer in CPIC drug advice: phenytoin's "avoid" for carriers of HLA-B\*15:02 was dropped, and the data file is republished.
- ✅ An ancestry detector's reference panel can be a module: the tables are designed and agreed with just-vcf.
- ✅ Article supplements: Europe PMC failed for 21 of 51 cited articles, PMC's open store has files for all 51. 0.16 reads that store first.

**Next** (dates are estimates)
1. Lead: open 0.16 and build it, among it two tables of facts about a trait, how inherited it is and how common ([the design](https://github.com/dna-seq/just-dna-compiler/blob/main/docs/proposals/PROPOSAL_0_16.md)).
2. You: desk [#1402](https://github.com/fogbank-isles/desk/issues/1402), may a module carry a table of reference people (default 2026-12-30: 0.16 goes without).
3. You: desk [#1455](https://github.com/fogbank-isles/desk/issues/1455), AlphaMissense in modules (default 2026-12-31: no).
