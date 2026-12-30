**Where it stands** (2026-12-30, 11:55). **0.16, the next feature release, is built and in its last review step.** One of its 30 items is being taken out
again, because it made 0.16 refuse ordinary tables that 0.15.3 accepts. It comes out after 2026-12-31 at the earliest, about 2027-01-03. The newest version on PyPI is 0.15.3.

**Results**
- ✅ A module can state how much of a trait is inherited, and how common a condition is and from what age.
- ✅ A module can carry an ancestry detector's reference panel, with the published reference people the maintainer allowed (D43). just-vcf 0.4.0 will read it.
- ✅ Article supplements come from PMC's open store, which has files for all 51 articles we tried; Europe PMC failed for 21 of them.

**Next** (dates are estimates)
1. Lead: take that item (RM674) out, fix one more fault (RM783), prove both against 0.15.3; then the full tests and the release.
2. Correspondence: tell the curators that 0.16 refuses their current heritability files (desk [#1533](https://github.com/fogbank-isles/desk/issues/1533), 2026-12-31 at 03:00).
3. You: desk [#1455](https://github.com/fogbank-isles/desk/issues/1455), AlphaMissense in modules (default 2026-12-31: no).
