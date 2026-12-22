# Upstream ledger — duckdb

Kept by the correspondence seat (`docs/seats/CORRESPONDENCE.md`); another seat that meets a symptom here sends it to the
correspondence seat rather than writing in this file. What pip installs is built from <https://github.com/duckdb/duckdb-python>
(tags `v<version>`, patches tagged on version branches such as `v1.5-variegata`), which vendors the engine from
<https://github.com/duckdb/duckdb>, where the release notes are. Clones as the liaison state file's
`duckdb-python` (watched) and `duckdb` (a reading aid, not watched) lines say.

## Marks

- **Read mark: `2.0.1`** (2026-11-20): duckdb-python's notes for `v1.5.6` (a pointer to the engine's),
  `v2.0.0` and `v2.0.1`, and the engine's changelogs for `v1.5.6`, `v2.0.0` and `v2.0.1`, read entry by entry.
- **Installed:** `1.5.6` (`uv.lock`, the 2026-11-17 bump, 830962e9; held on 1.x until RM344 lands, though `--upgrade` picks 2.0.1; held again at the 2026-12-08 bump with `uv lock --upgrade-package 'duckdb==1.5.6'` after `--upgrade`, RM344 still open; RM344 shipped, but held on 1.5.6 from 2026-12-22 until RM629's second half; that landed the same day, and the move to 2.0.1 is with the lead on `correspondence/duckdb-2-lock`). Pin: `duckdb>=1.3.0` in `enricher/pyproject.toml` (core) since RM629's first half (5a4f4259). **No upper
  bound.**

## What we use of it

The enricher's runtime passes read snapshots with duckdb (`@duckdb-vs-polars`); it writes nothing we publish.

| Ours | Theirs | What it decides |
| --- | --- | --- |
| `enricher/src/just_dna_enricher/clinvar.py:83`, `:269`; `clinpgx.py:215`; `gene_metrics.py:178`; `drug_labels.py:403`; `pharmvar.py:372`; `cpic.py:614`; `gene_spans.py:112`; `pubmind.py:96`; `resolver.py:63` | `duckdb.connect(":memory:")`, SQL over `read_parquet(...)`, `fetchall()` | every snapshot lookup |
| `enricher/src/just_dna_enricher/resolver.py:78`, `:86` | `duckdb.connect(<file>, read_only=True)` | the deprecated `.duckdb` Ensembl reference: **its storage format is a version question** |
| `enricher/src/just_dna_enricher/gene_spans.py:146`, `:158`; `lookup.py:363`, `:583`, `:678` | `duckdb.Error` | which failures are handled |
| `enricher/tests/test_query_shapes.py:104` | the text of `EXPLAIN` | pins that the batch lookup is a hash join (`@hash-the-probe`) |

## Verdicts

### 2.0.0, measured as a whole — one test's string match breaks; behaviour holds (2026-11-03)

- `uv run --isolated --with duckdb==2.0.0 pytest enricher/tests`: 2280 passed, 68 skipped, **1 failed**,
  in 9 minutes. The same file passes on 1.5.5 (9 passed).
- The failure is `test_lookup_clin_sig_is_a_hash_join_not_an_or_chain`, which asserts `"HASH_JOIN" in plan`.
  2.0's `EXPLAIN` renders the operator as `Hash Join` (the renderer was unified in duckdb/duckdb#23222), and the plan it printed is still an INNER hash join on
  `chrom, start, ref, alt`. The timing test beside it (`…beats_the_or_chain_by_an_order_of_magnitude`) passed
  under 2.0, so the query shape held.

**Sorted: breaks us, in a test only.** The test reads a display string that 2.0 changed. The fix is the
test's (match the operator case-insensitively with `_` and space treated alike, or read the plan another way),
and it belongs to the lead. Sent to the lead 2026-11-03.

- **Storage, measured both ways:** a file 1.5.5 wrote (a table and a view over a parquet) opens read-only under
  2.0.0 and both answer. A file 2.0.0 wrote is refused by 1.5.5: `IOException: Trying to read a database file
  with version number 999, but we can only read versions between 64 and 68`. `resolver.py:78` and `:86` open
  `ensembl_variations.duckdb` with no handler around the `connect`, so a 2.0-built cache read by a 1.x enricher
  raises instead of falling back to the parquet `data/` beside it, which the function does for an empty or
  stale database. just-dna-lite opens the same file (`just_dna_pipelines/annotation/duckdb_assets.py:170`,
  `:238`). The path is deprecated (removed at 1.0). The one exposure is a machine where one side runs 2.0 and
  the other 1.x.
- **Client side** (duckdb-python 2.0 notes): Python 3.10 dropped (we require 3.13); `fetch_arrow_table`,
  `fetch_record_batch`, `arrow(n)` and `pl()` on an `execute()` result removed (we call none of them); results
  stream, so an error late in a query raises from the fetch. In the sites read (`gene_spans.py:146`, `:158`) the
  `fetchall()` sits inside the `duckdb.Error` handler; the suite passed. 2.0 deprecates the implicit
  table-function string (`FROM 'x.parquet'`); we always write `read_parquet(...)`.

**No cap** (the person, 2026-11-04). Nothing we publish is written by duckdb. Filed by the lead: the test as
**RM343** (done, 7350955), the resolver crash as **RM344** (patch, unattended).

**Lock schedule (the liaison's, 2026-11-04):** move `uv.lock` to duckdb 2.x once RM344 has landed. Before that,
a 2.0 lock would build caches that a 1.x enricher crashes on.

### 2.0.1, the second lock trial — green with RM629 whole (2026-12-22)

RM629's halves 2–4 landed on `main` (ef5e15c6, the lead's) over half 1 (5a4f4259). The lock moved to 2.0.1 alone
from 855f08ce (branch `correspondence/duckdb-2-lock`, b103ae04, pushed, handed to the lead to verify and merge: a new
major). The **full** suite on 2.0.1: 11223 passed, 157 skipped, 1 xfailed, 1 failed; the failure,
`test_new_public_names_in_tier_reference` (`is_database_open_failure` has no ENRICHER.md line), is red on `main` under
1.5.6 too, not the major. No new warning: the 7 ResourceWarnings in `test_module_subjects.py` and 4 of our own
`ensembl_cache` deprecation, both known. ruff, `ruff format --check`, the key type gate and the strict docs build pass.
**Verdict: 2.0.1 is safe for an enricher carrying RM629 (0.12.3), with no `duckdb<2` cap.** The enricher on PyPI
(0.12.1, read 2026-12-22 01:43 UTC) is not: consumers hold 1.x until 0.12.3 is published, then are told.

**The shared cache's `ensembl_variations.duckdb` is never written here** (read at 07c7b753, 2026-12-22, asked by
just-module-creator/liaison, 653813112): the enricher opens it `read_only=True` only (`resolver.py:162`), and no tier
creates it (just-dna-lite/pipelines build it). The one duckdb file we write, the dbsnp-history builder's
`history.duckdb`, is in a temporary directory. So our 2.x lock writes no file the consumers' 1.x readers share;
their `duckdb<2` cap guards against a 2.x writer of their own. A new writer of that file here must say so to them.

### 2.0.1, the lock trial — the 11-20 verdict is refuted: our 0.9 code breaks on it (2026-12-22)

RM344 shipped in 0.12.0, so the lock was moved to 2.0.1 alone (`uv lock --upgrade-package duckdb`, branch
`correspondence/duckdb-2`, from `origin/main` 27a78ae6). The **full** suite: 210 failed, 11001 passed, 5 errors. The
2026-11-20 run below was clean because it predates the code: the two `list_transform` lambdas in `key_compare.py`
came with 0.9 (RM430 follow-up 0271891f, 2026-11-18, and RM454 9a0f91a7, 2026-11-26, both on the 0.9 branch then).
Filed as **RM629** (high, a patch), the four causes with their `path:line`:

- **The arrow lambda is refused** (`BinderException: Deprecated lambda arrow (->) detected`): 191 failures, every
  folded-key compare. `lambda x: ...` reads from **1.3.0** on (1.1.3 and 1.2.2: `ParserException`, Python 3.12 wheels),
  so the fix raises our floor to `duckdb>=1.3.0`. Built by this seat as a patch on `main`.
- **Untyped `duckdb.Error`** where 1.x typed one: a parquet "Footer length error in file", and a `.duckdb` "Corrupt
  database file: computed checksum". `is_parquet_read_failure` and RM344's `IOException` handler miss both. The lead's.
- **Parameters bind in textual order** in `COPY (… ?) TO ?` (one test passed them destination first), and a
  connection with an open result refuses a second statement (one test). Tests only; no production `COPY … TO ?`.

Static checks on 2.0.1 pass: ruff, `ruff format --check`, the key type gate, CI's `httpfs` install, the strict docs
build. **Lock schedule:** 2.x once RM629's second half lands. **No cap yet** (the 2026-11-04 "no cap" rested on the
11-20 verdict this run refuted): whether the next enricher patch carries `duckdb<2` depends on whether it carries
RM629's second half, the lead's call at that cut. Consumers read 2026-12-22 01:20 CET: the registry, module-creator and
just-dna-lite all lock 1.5.6; module-creator also constrains `duckdb<2`.

### 2.0.1 — nothing for us; the suite passes whole (2026-11-20)

A bug-fix release on `v2.0-cyanoptera`, published to PyPI 2026-11-20T13:35Z. duckdb-python's half fixes hangs at
interpreter exit, wrong reads of strided pandas/numpy views, Arrow layouts, `map()` types and `TIMESTAMPTZ` through
`zoneinfo`; we scan none of those (our sites read parquet by SQL and `fetchall()`). One fix touches the streaming
results noted under 2.0.0: a fetch whose conversion fails now ends its result, so the next statement no longer raises
`ResourceInUseException`; every site of ours opens its own connection and executes once, so it never met that. The
engine's half is backports (append casts, `ANY`/`ALL` over `ARRAY(SELECT …)`, Parquet writer stats, join ordering)
and extension bumps; a parse error now aborts the active transaction, and our SQL is fixed text.

- `nice -n 19 uv run --isolated --with duckdb==2.0.1 pytest enricher/tests -n 4`: **3793 passed, 116 skipped**, in
  6 minutes. The 2.0.0 string-match failure is gone (RM343's fix).
- The lock schedule stands: still on 1.5.6 until RM344 lands (open, 2026-11-20).

### 1.5.6 — nothing for us; the refusal of a 2.0 file reads differently (2026-11-04)

A bug-fix release on `v1.5-variegata`. Its wrong-result fixes are in Top-N window elimination, `UNION ALL` common
subplans, LIMIT through volatile projections and hive partition columns; our SQL uses none of these (grepped over
the ten files that import duckdb).

- **Storage, measured:** a file 1.5.6 wrote opens read-only under 1.5.5 and 2.0.0. A file 2.0.0 wrote is still
  refused by 1.5.6 with the same type, `duckdb.IOException`, but #25573 changed the message: `version number 69,
  but we can only read versions between 64 and 68. The database file was created with a newer version of DuckDB.`
  1.5.5 said `version number 999`. **RM344's handler must key on the exception type, never on the text.** RM344's
  entry quotes the 1.5.5 message.

### 2.0.0, read entry by entry — the measured verdict stands (2026-11-04)

- **duckdb-python 2.0: results stream.** An open result holds its connection, and a second `execute()` replaces
  it. Every site we have (`cpic.py:617`, `clinpgx.py:217`, `pharmvar.py:374`, `clinvar.py:230`,
  `drug_labels.py:405`, the `rows = con.execute(...)` sites) opens its own connection, executes once and calls
  `fetchall()` at once, and reads `cursor.description` before the fetch, which the suite exercised on 2.0. We call
  no relation method that 2.0 removed (`fetchone`/`fetchmany`/`fetch_df_chunk`/`execute` on a relation), no Arrow
  export, no `register`, and no `con.sql`.
- **The engine changelog** is about 840 pull requests, most of them internal (parser, C API, extensions, CI).
  Behaviour changes that could reach SQL like ours:
  - integer division by zero raises (#25004); our SQL does not divide;
  - collations without ICU (#24403, #24463); our `ORDER BY` uses the default binary collation;
  - `preserve_identifier_case` has three states (#24375);
  - a `utf8_validation` option on the Parquet reader (#24743);
  - the implicit table-function string is deprecated (#23350); we always write `read_parquet(...)`.

  None changed a result in the 2.0 suite run.
- **Levers, nothing to act on:** 2.0 prunes Parquet row groups for `IN` lists and `IS NOT DISTINCT FROM`, and
  applies bloom filters there (#24101, #24374, #24338). The batch lookups already probe through a hash join over a
  temporary table (`@hash-the-probe`), so these speed nothing we rely on.

## Our pieces that duplicate an upstream feature

None found.

## Outbound

None.
