# Mirrored deletions at CFTR F508del and UGT1A9 rs3832043 (RM533)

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

The rs3832043 extracts use the same snapshots, column order, credits and terms.
`clinpgx_rs3832043.tsv` selects every row with `rsid = rs3832043` from the same
`annotations.parquet`, retaining `DEL/T`, `T/del`, `del/T` and the homozygotes as published.
`ensembl_rs3832043.tsv` selects every `id = rs3832043` row from
`data/homo_sapiens-chr2.parquet` at GRCh38 2:233671807. The padded `ATT>AT` and
`ATT>ATTT` reduce to `AT>A` and `A>AT`. The other lengths stay in the fixture so the
test also exercises the choice of a one-base deletion at a multiallelic site.
