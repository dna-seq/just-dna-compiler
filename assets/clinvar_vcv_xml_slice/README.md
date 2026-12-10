# ClinVar VCV XML slice (RM495)

Real records for the assertion-method column on `citations.parquet`, cut by the lead on 2026-12-10; eight records since S174's two joined, and a VCF cut of the four of them a GRCh38 draft can reach.

- `ClinVarVCVRelease_slice.xml.gz`: whole `<VariationArchive>` records, copied byte for byte from
  `https://ftp.ncbi.nlm.nih.gov/pub/clinvar/xml/ClinVarVCVRelease_00-latest.xml.gz`, release **2026-11-29**
  (6.1 GB, md5 `0a0d4d4bfeabf093f13c7ba0d046ec22`), inside that file's own XML declaration and root element
  (`ReleaseDate="2026-11-29"`), closed with its closing tag. Gzipped with `gzip -n`, so the bytes carry no timestamp.
- `clinvar_GRCh38_slice.vcf.gz`: the header and every record of ClinVar's GRCh38 `clinvar.vcf.gz` whose ID is one of
  these variations, byte for byte, from the **2026-11-29** file (`fileDate=2026-11-29`, the XML's release; the lane's
  2026-12-01 rebuild). Four of the eight are in it: 43688 (TGFBR2, Benign), 42504 (MYBPC3, Uncertain significance),
  933226 and 1807413 (SHOX, Pathogenic/Likely pathogenic and Pathogenic). 57048, 1048149, 4575 and 58212 have no
  record in that VCF, so a draft cannot reach them; their roles are reachable through the citations table only.
  Cut on 2026-12-10 for RM495 step 3 (a draft over the three files), gzipped with `gzip -n`.
- `var_citations_slice.txt`: the header and every row of ClinVar's `var_citations.txt` (fetched 2026-12-01) for the
  same variations, byte for byte (S174's two records, 933226 and 1807413, added the same day from the 2026-11-17 copy,
  whose sha256 still matches its record; their rows are identical in both), PubMedCentral rows included. A different release from the XML on purpose: ClinVar
  publishes the two on their own cadence, and the skew is one of the cases below.

What each record covers. "Method" means a PubMed citation inside an SCV's `AttributeSet` that also holds
`<Attribute Type="AssertionMethod">`; trait-context citations (inside a `TraitSet`) are not counted.

| VariationID | PMID | Occurrences in the XML | Role |
|---|---|---|---|
| 42504 | 24033266 | one, an assertion method | `only`; the variation has no other PubMed citation |
| 43688 | 24033266 | an assertion method | `only` |
| 43688 | 16799921 | the aggregate classification and an SCV's classification | `never` |
| 57048 | 21844811 | an assertion method in one place, an SCV-level citation in another | `partly` |
| 1048149 | 25741868 | an assertion method (ACMG 2015) | `only` |
| 1048149 | 33546218 | aggregate, SCV and an SCV's test `<Method>` element | `never`: a `<Method>` citation is not an assertion method |
| 1048149 | 20301590 | a `TraitSet` only | not counted; not in `var_citations_slice.txt` either |
| 4575 | 11567139 | aggregate and an SCV's observed data | `never` |
| 4575 | 20301537, 28359099 | a `TraitSet` only | not counted; not in `var_citations_slice.txt` |
| 58212 | 21844811 | an assertion method and an SCV-level citation | `partly` |
| 933226 | 25741868 | one, an assertion method (`ACMG Guidelines, 2015`); S174's first record | `only` |
| 1807413 | 26467025 | one, an assertion method (`Athena Diagnostics Criteria`); S174's second record | `only` |
| 933226, 1807413 | 20301394 | a `TraitSet` only (a GeneReviews chapter on the trait) | not counted; not in `var_citations_slice.txt` |
| 58212 | 24849541 | absent from the 2026-11-29 XML, present in the 2026-12-01 `var_citations.txt` | unanswered (null) |
The roles were read by the lead's probe (`probe_full.py`, a stdlib `iterparse` pass over the whole release, kept
outside the repository); a test re-derives them from the fixture rather than trusting this table.
