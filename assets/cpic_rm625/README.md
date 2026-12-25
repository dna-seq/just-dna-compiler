# CPIC drafting fixture for RM625

This slice comes from [CPIC](https://cpicpgx.org), part of ClinPGx, via the
[CPIC API](https://api.cpicpgx.org/v1). The local snapshot
`cpic_snapshot_b0ffd4c6f010` was built on 2026-09-02 at 23:16:37 UTC.
The slice was extracted on 2026-12-24. CPIC data and this subset carry
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
The [ClinPGx data usage policy](https://www.clinpgx.org/page/dataUsagePolicy)
also prohibits sale for private or commercial use.

Only the three tables read by the gene drafts are included. Each retains every
row for the four genes, in source order, so a missing pair or a name collision
cannot disappear through sampling. No cells were edited. The full snapshot's
release record and digest describe more data and do not apply to this subset.

To reproduce the slice, check the dataset label in the source `release.json`
and run this from the workspace root with the locked Polars version.

```sh
uv run python - <<'PY'
from pathlib import Path

import polars as pl

source = Path("/just-dna-cache/cpic/data")
dest = Path("assets/cpic_rm625/data")
dest.mkdir(parents=True, exist_ok=True)
for table in ("alleles", "allele_definitions", "diplotypes"):
    path = source / f"{table}.parquet"
    rows = pl.read_parquet(path).filter(pl.col("gene").is_in(["G6PD", "CFTR", "HLA-B", "CYP2D6"]))
    rows.write_parquet(dest / path.name)
    assert pl.read_parquet(dest / path.name).equals(rows)
PY
```
