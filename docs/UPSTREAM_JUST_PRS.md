# Upstream ledger — just-prs

Kept by the correspondence seat (`docs/seats/CORRESPONDENCE.md`); another seat that meets a symptom here sends it to the
correspondence seat rather than writing in this file. just-prs (<https://github.com/dna-seq/just-prs>, clone
`/data/sources/just-prs`, PyPI `just-prs`) scores PGS Catalog scores against a genome and publishes the HuggingFace
dataset `just-dna-seq/pgs-catalog`. It is an upstream of ours since RM542 (0.12): `pgs.csv` binds a Catalog score,
and D14 pins `pgs.csv.scoring_digest` to just-prs's *logical* scoring digest (`v<N>:<hex>`). It is also a consumer
beside us: just-dna-lite installs it with our enricher. It has no seats, so a note goes into its tree uncommitted,
`docs/UPSTREAM_FROM_JUST_DNA_FORMAT.md` (opened by the pm, 2026-12-14); a post on its forge waits on the person's word.

## Marks

- **Read: origin/main `d70d1a0`, PyPI 0.11.0**, 2026-12-14. The local clone is 42 commits behind its origin; read
  `origin/main`, never the checkout.

## What we use of it

| Ours | Theirs | What it decides |
| --- | --- | --- |
| `pgs.csv.scoring_digest` (RM542, D14) | `sample_scores/fingerprints.py:36` `scoring_fingerprint()`, `v<N>:<hex>` | whether a bound model still matches the Catalog score |
| the PGS lane, if one is built (RM542) | `data/metadata/scores.parquet` in `just-dna-seq/pgs-catalog` | where a published logical digest per (pgs_id, build) would live: not asked yet, waits on the pm (649845783) |

## Symptoms

- **2026-12-14, the lead (649845845): the column named `scoring_fingerprint` holds the file-bytes digest.** At
  d70d1a0 the logical `scoring_fingerprint()` has no production caller; `engine.py:542` and `lookup.py:46` both
  return `scoring_file_fingerprint(path)`, which lands in the checkpoint key's `scoring_fingerprint` column
  (`checkpoints.py:45`). The docstring says the bytes digest is deliberate (bounded planning over 5k+ files); the
  name misleads a reader taking it for D14's logical digest. Verified by this seat; written into the note as item
  11, beside the pm's item 10 (the same split, seen from the lookup side).
- **2026-12-14: just-prs caps `huggingface-hub>=1.29.0,<2.0`** (`just-prs/pyproject.toml:18` at d70d1a0); our
  enricher floors `>=0.34.0` with no cap, and our own lock is on 2.6.0. No conflict today: just-dna-lite (ca44850)
  resolves enricher 0.11.0 and just-prs 0.11.0 together on huggingface-hub 1.33.0. It becomes one if we ever floor
  `>=2`: re-read their cap before such a floor.
