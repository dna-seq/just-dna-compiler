# Pharmacogenomics sources, ranked by their terms

**Subject:** RM282's question: is there a pharmacogenomics source whose terms allow a commercial module?
**Date:** 2026-12-25, by the pm. **Basis:** each terms page read whole at its source, not through a summary.
**This is evidence, never contract**, and it is not a legal opinion; the points for a lawyer are in § 4.

**The answer: yes, for part of what we already read.** CPIC states that its content is CC0. This repository has recorded
CPIC as CC BY-SA with a bar on sale since 2026-08-02, a statement CPIC does not make. One part is not settled by CPIC's
word alone: its allele definitions are maintained from PharmVar, which bars sale (§§ 1 and 4).

## 1. CPIC states CC0

ClinPGx's [data usage policy](https://www.clinpgx.org/page/dataUsagePolicy) ("Last modified: 11/06/2026", rendered in a
browser 2026-12-25; the stripped text hashes to `bd29b8802391f469…`) is one page with **three licences**, listed at its top:
"ClinPGx", "CPIC guidelines and content", "PharmCAT". The section "CPIC License" reads:

> CPIC resources are freely available for use by anyone. All curated content published by CPIC is available free of
> restriction under the CC0 1.0 Universal (CC0 1.0) Public Domain Dedication. However, CPIC requests that you give
> attribution to CPIC whenever possible and appropriate […]
>
> The CPIC database and API are also bound by these licensing and terms of use.

The no-sale sentence ("to use the data for research purposes and not with any intent to offer all or any part of the data
for sale as a commercial item") stands on the same page in another section, "ClinPGx/PharmGKB data".

| Where CPIC states its terms | Date | Says |
|---|---|---|
| `LICENSE.md` of [cpicpgx/cpic-data](https://github.com/cpicpgx/cpic-data/blob/development/LICENSE.md), the database's repository | added 2020-10-14, last changed 2026-03-09 | CC0 |
| `cpicpgx.org/license/`, [archived](https://web.archive.org/web/20240529155347/https://cpicpgx.org/license/) | 2024-05-29, and again 2025-05-26 | CC0 |
| ClinPGx's policy page, "CPIC License" | last modified 2026-11-06, read 2026-12-25 | CC0 |

**How the error arose.** `licensing.py` and `cpic.py` reason that `cpicpgx.org/license/` redirects to the ClinPGx
policy, "so its terms are ClinPGx's terms". The redirect is real, and it lands on a page that states CPIC's terms
separately. The page needs JavaScript: a plain fetch returns an empty shell.

**Not established:** whether the CPIC section was on that page on 2026-08-02. The archive's captures of 2026-07-17,
2026-08-03 and 2026-10-24 render as "Resource Not Found". The repository's `LICENSE.md` said CC0 on that day.

**CPIC's allele definitions come from PharmVar.** The change log in CPIC's own database dump (v1.25.0, 2023-04-13) says
so repeatedly: "updated alleles based on PharmVar update", "based on the PharmVar API content for rs746071566 …". 90
change-log entries and 49 file notes name PharmVar or PharmGKB. The `pharmvarid` column is empty in every row, in the dump
and in the live API, so no row says which definitions these are. The `pair` table also carries PharmGKB's level of evidence
(380 of 579 rows in the dump); this workspace does not read that column.

**What CPIC serves** (live API counts, 2026-12-25): 2,159 recommendations, 635 gene-drug pairs, 29 guidelines, 324
drugs, 112,880 diplotype results, 1,379 alleles and 1,355 allele definitions over 22 genes. These are the
tables this workspace drafts from. The full database is one file per release, linked from the repository's changelog.

## 2. The other candidates

| Source | Terms, as read | Independent of ClinPGx? | What it could feed | Verdict |
|---|---|---|---|---|
| **FDA Table of Pharmacogenetic Associations** | public domain: the [website policy](https://www.fda.gov/about-fda/about-website/website-policies) says the site's text is "not copyrighted", "unless otherwise noted", and the table's page notes nothing | yes | drug recommendations by phenotype: 147 rows (82, 25 and 40 in its three sections), page dated 2026-09-10 | usable; HTML only, no bulk file |
| **openFDA drug labels** | CC0, except works "clearly marked" as a third party's | yes | nothing as it stands: the `pharmacogenomics` section is prose, on 538 labels | terms fit, shape does not |
| **ClinVar "drug response"** | already a commercially usable lane here | no for 132 of 2,606 records (submitted by ClinPGx); the rest not examined | nothing per drug: our snapshot's 1,885 such rows have no drug column | no new source |
| **DPWG guidelines** | per article; of 16 records Europe PMC finds by title, one journal paper (PMID 31745289) and two preprints state CC BY, the rest state nothing | yes | recommendations, by hand, one paper at a time | not a dataset |
| **Open Targets pharmacogenomics** | the platform is open | no: it is built from ClinPGx's `summaryAnnotations.zip` ([CLINPGX_ARCHIVES](CLINPGX_ARCHIVES.md) § 3) | | same terms as ClinPGx underneath |
| **ClinPGx's own annotations, PharmVar** | CC BY-SA, no sale. ClinPGx re-read 2026-12-25, unchanged; PharmVar not re-read | | | stay gated |

RM166 closed its FDA half on "no copyright or public-domain statement on the page at all". That is still true of the page;
the statement is on the site's policy page, which covers it.

## 3. What this leaves

- **Per-genotype annotations** (`pharm_variants.csv`) have no commercially usable source: they come from ClinPGx's own
  annotations only, among the sources read here (§ 5 lists what was not).
- **CPIC's own curation** (allele function, phenotypes, recommendations, gene-drug pairs) can be recorded as CC0.
- **CPIC's allele definitions** wait on § 4, point 1.

## 4. For a lawyer, not settled here

1. Whether CPIC's CC0 reaches allele definitions it took from PharmVar, whose terms bar sale.
2. "By accessing the data on the website, you are agreeing to the following" stands in the ClinPGx/PharmGKB section. It is
   read here as not reaching the CPIC section, which states its own terms. But since 2026-03-09 the repository's
   `LICENSE.md` links "these licensing and terms of use", its sentence on the database and API, to the whole policy page.

## 5. Not looked at

- Sources that need an account, a key or an accepted licence (DrugBank, the KNMP's own database).
- PGxDB, whose data terms were not found on its front page.
- NCBI's Medical Genetics Summaries: the page answered with a browser check.
- DailyMed: its page was fetched, and its terms were not read.
- The definition files bundled with PharmCAT.
- Drug-response claims inside two lanes this workspace already has: CIViC's predictive evidence and the GWAS Catalog's
  drug-response traits.
