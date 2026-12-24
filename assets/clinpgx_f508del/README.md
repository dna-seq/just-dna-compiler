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

## Placement witnesses and two more mirrored sites

The `*_mirrors.tsv` files use the same ClinPGx and Ensembl releases, columns, credits
and terms as above. They also include placement records from NCBI ClinVar
(`clinvar_2026-12-08`, lookup columns) and ClinVar-GKM
(`clinvar_gkm_2026-11-29`, indel slice). Neither witness holds rs3832043. Its real
answer is `unplaced`, so only its non-carrier rows are drafted.

* At ABO rs56392308 (GRCh38 9:133255669), Ensembl's padded `CGG` yields `CG>C`,
  `C>CG` and `CGG>C` after trimming each ALT. Both witnesses hold `CG>C`.
* At NUDT15 rs746071566 (GRCh38 13:48037782), both witnesses hold `AGGAGTC>A`
  and `A>AGGAGTC`. Neither holds `A>AGGAGTCGGAGTC`, so the insertion locus as a
  whole is `unplaced`.

Run from the workspace root with those four snapshots under `/just-dna-cache`.

```sh
nice -n 18 uv run python - <<'PY'
from pathlib import Path
import polars as pl

cache = Path("/just-dna-cache")
out = Path("assets/clinpgx_f508del")
ids = ["rs56392308", "rs746071566"]
for name, paths, key, columns in [
    ("clinpgx", "clinpgx/data/annotations.parquet", "rsid",
     pl.read_csv(out / "clinpgx.tsv", separator="\t").columns),
    ("ensembl", [cache / f"ensembl_variations/data/homo_sapiens-chr{c}.parquet"
                 for c in (9, 13)], "id", ["chrom", "start", "ref", "alt", "id"]),
    ("clinvar", "clinvar/data/*.parquet", "rsid", ["chrom", "start", "ref", "alt", "rsid"]),
    ("clinvar_gkm", "clinvar_gkm/data/clinvar_gkm-indels.parquet", "rsid", "*"),
]:
    source = pl.scan_parquet(cache / paths if isinstance(paths, str) else paths)
    wanted = ids + ["rs3832043"] if name.startswith("clinvar") else ids
    rows = source.filter(pl.col(key).is_in(wanted)).select(columns).collect()
    assert set(rows[key]) == set(ids)
    rows.write_csv(out / f"{name}_mirrors.tsv", separator="\t")
PY
```
