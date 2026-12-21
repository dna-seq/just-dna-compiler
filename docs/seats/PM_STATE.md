**Where it stands** (2026-12-21, early). 0.12.1 is on PyPI. **0.12.0 is on PyPI.** 0.13, the next fix release, holds fourteen items and now
cuts only after just-dna-registry, just-module-creator and just-dna-lite have integrated 0.12.0 and their minor-sized
bugs are built in (D24). The GWAS Catalog's downloads are probed and planned for 0.14 (D23). One desk question waits on you (Next 4).

**Results**
- ✅ The GWAS Catalog's bulk files match the live API on every field, but only through their experimental parquet. It is
  the one form that carries the association id, and it runs one release behind. Measured on 2,985 associations from
  three modules at the same release (`docs/probes/GWAS_CATALOG_BULK.md`).
- ⚠️ The live GWAS pass could not fetch the longevity module at all: one slow page outlasts its timeout. Filed as RM606, a patch.

**Next**
1. Lead: 0.12.2: RM616 (the injected-client regression 0.12.1 shipped), then RM614.
2. Lead: 0.13's sixteen items; its cut waits on just-module-creator and just-dna-lite integrating 0.12 (the registry has).
3. You: desk [#910](https://github.com/fogbank-isles/desk/issues/910), the table shape for Hart 2013's colour tree (default: columns on meta.csv), under the 0.14 interview [#909](https://github.com/fogbank-isles/desk/issues/909).
4. Pm: size what the consumers report from integrating 0.12. Sized into 0.13 tonight: RM615, RM616's minor half.
