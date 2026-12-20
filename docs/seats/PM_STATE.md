**Where it stands** (2026-12-20, late). **0.12.0 is on PyPI.** 0.13, the next fix release, holds fourteen items and now
cuts only after just-dna-registry, just-module-creator and just-dna-lite have integrated 0.12.0 and their minor-sized
bugs are built in (D24). The GWAS Catalog's downloads are probed and planned for 0.14 (D23). One desk question waits on you (Next 4).

**Results**
- ✅ The GWAS Catalog's bulk files match the live API on every field, but only through their experimental parquet. It is
  the one form that carries the association id, and it runs one release behind. Measured on 2,985 associations from
  three modules at the same release (`docs/probes/GWAS_CATALOG_BULK.md`).
- ⚠️ The live GWAS pass could not fetch the longevity module at all: one slow page outlasts its timeout. Filed as RM606, a patch.

**Next**
1. Lead: 0.12.1: RM577–RM579, RM585, RM590, RM591, RM592, RM595–RM597, RM606.
2. Lead: 0.13's fourteen items; its cut waits on the three consumers' 0.12.0 integration (correspondence tracks them).
3. Pm: size what the consumers report from integrating 0.12.0. Four sized into 0.13 so far: RM610, RM611, RM612's public half (module-creator), RM613 (registry).
4. You: desk #907, whether to send EBI a short email asking for an association id in the TSV (default: nothing sent).
5. Pm: 0.14's interview, with RM607–RM609 (the GWAS lane, gene/trait drafting, summary statistics).
