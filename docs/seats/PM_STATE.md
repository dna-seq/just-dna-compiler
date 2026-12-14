**Where it stands** (2026-12-14). The current release is **0.11.0** (all three packages, on PyPI since 2026-12-10).
**0.12 is built, reviewed and ready to cut**; the lead's notes say the cut waits on one step of yours, the ClinVar
snapshot upload. 0.13,
a fix release of 16 decided items, is prepared behind it with no question for you; the lead publishes it itself (D3).

**Headline results**
- ✅ The 22 reference modules recompile under 0.12 to the same digest as under 0.11 (measured before the last
  patches on `main`; the lead re-runs it at the cut). A re-derive does move five derived tables; the upgrade note
  lists them.
- ✅ 0.12's reviews: the consumers' preview found nothing; two review rounds found three blockers, all fixed.
- ✅ Measured for 0.13: 58,823 merged rsIDs point at a withdrawn dbSNP record; about 12,900 of them can still be
  placed. One dbSNP build, one snapshot.
- ✅ Decided today: the old round-trip limit on GRCh37 modules (RM69) has been fixed since 0.8.0, and a test holds
  it; the lead moves the entry to the history.

**Next**
1. ⏳ You: upload the rebuilt ClinVar snapshot to the hub ([desk #698](https://github.com/fogbank-isles/desk/issues/698)). Then the lead cuts 0.12.0.
2. ⏳ You: publish 0.12.0. The pm opens 0.13 the same hour, and the lead branches it.
3. ❓ Optional before that publish: [desk #709](https://github.com/fogbank-isles/desk/issues/709), when dbSNP and Ensembl disagree on an rsID, which wins. Built as "dbSNP wins"; switching is one line.
4. Lead: build 0.13's 16 fixes and publish 0.13 (D3); the patches on `main` ride the 0.12 cut.
