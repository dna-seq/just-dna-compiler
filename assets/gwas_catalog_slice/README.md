# NHGRI-EBI GWAS Catalog slice (RM607 fixture)

Collected on 2026-12-24 from the [2026-11-19 bulk release](https://ftp.ebi.ac.uk/pub/databases/gwas/releases/2026/11/19/)
and [REST v2](https://www.ebi.ac.uk/gwas/rest/api/v2/). The date in the release path identifies the
bulk files. The API records are a separate reading of the same associations.

- `parquet_associations.json` keeps every column of selected rows from the first and last row groups of
  `experimental/parquet/associations.parquet`. The fixture stores Float32 values as short decimals.
  `release_tree` in `enricher/tests/test_gwas_catalog.py` restores the export's types and folder layout.
- `api_associations.json` holds the corresponding v2 records as served. A single linked SNP is an
  object here and a list in the export. Association 19317440 names rs1800562 in its allele text and
  links rs1408272 in both files. These records alone cannot establish how a query for a merged rsID behaves.
- `api_ancestries.json` keeps the fields the pass reads from each study's v2 ancestries.
  `gwas-catalog-ancestry.tsv` represents those stages in the bulk table's columns. In both files the
  replication stage for GCST006926 was constructed to test the comma inside
  `Other (Australia, New Zealand)`.
- `genomic-contexts.json` includes Ensembl and NCBI contexts for rs7772063 from the first row group of
  `experimental/parquet/genomic-contexts.parquet` and for rs1800562 from v2's `/genomic-contexts`.

Credit the [NHGRI-EBI GWAS Catalog](https://www.ebi.ac.uk/gwas/). The [EMBL-EBI terms of use](https://www.ebi.ac.uk/about/terms-of-use)
expect attribution and add no restrictions on use or redistribution beyond the original data owners'
terms. The Catalog supplies the data as is. The terms of the underlying publications remain separate
(`licensing.GWAS_CATALOG_TERMS`).
