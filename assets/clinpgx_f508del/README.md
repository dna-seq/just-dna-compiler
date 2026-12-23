# CFTR F508del (RM533)

Recorded 2026-12-23 from the two local snapshots. The TSVs keep the source cells and
row order. The tests write these columns back to parquet in temporary snapshot directories.

* `clinpgx.tsv` contains the columns the drafter reads for `rsid = rs113993960` in
  `clinpgx_2026-08-05/data/annotations.parquet`, built from [ClinPGx summary annotations](https://api.clinpgx.org/v1/download/file/data/summaryAnnotations.zip)
  (archive SHA-256 `929ba092d22c53798fdb6cecf3cc2053e3bf478ed8efb4babb8c100cb47240e2`).
  Credit [ClinPGx](https://www.clinpgx.org/page/citingClinpgx). The [bundled terms](../clinpgx_annotations_slice/LICENSE.txt)
  apply to this extract, including share-alike and no sale.
* `ensembl.tsv` contains the lookup columns for the same id at GRCh38 7:117559590 in
  [Ensembl](https://www.ensembl.org) variation, `just-dna-seq/ensembl_variations_split`,
  release `ensembl-variation-2026_07_13-vep116.0`, `data/homo_sapiens-chr7.parquet`.
  The duplication shares the padded REF with the deletion in the file.
