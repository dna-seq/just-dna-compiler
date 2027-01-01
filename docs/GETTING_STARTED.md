# Install and first run

Four commands to compile a real module and verify it. Everything below was run against the
`reference_examples/apoe_epsilon` module in this repository; the output is quoted as it came back.

## 1. Install

Add the tier you need. Each pulls the ones beneath it, so you never install more than one.

**Read and verify** — `uv add just-dna-format`

:   The schema and integrity contract: the pydantic models for the authored spec and the compiled
    `manifest.json`, the digest helpers, and Ed25519 signature verification. No CLI — it deliberately
    ships none, because Typer would breach its pydantic-plus-cryptography dependency floor.

**Compile** — `uv add just-dna-compiler`

:   Adds the `just-dna-compiler` command. Pure-Python and network-free: it consumes an injected
    `resolution.csv` rather than looking anything up.

**Resolve and draft** — `uv add just-dna-enricher`

:   Adds `just-dna-enricher`. The only package that fetches anything, and the one that *produces* the
    `resolution.csv` the compiler consumes.

**Only on a CPU without AVX2** — `uv add 'just-dna-compiler[compat]'` or `uv add 'just-dna-enricher[compat]'`

:   Since 0.9.0. Polars' default runtime needs AVX2, FMA and BMI2, and on an older server (an Ivy Bridge
    Xeon has plain AVX only) `import polars` dies with an illegal instruction. The `compat` extra adds
    polars' compatibility runtime (`polars[rtcompat]`, SSE4.2 only), which polars loads in place of its
    default one whenever it is installed. It is slower, so leave it off a machine that has AVX2:
    `grep -o -w -E 'avx2|fma|bmi2' /proc/cpuinfo | sort -u` printing all three means you do not need it. Checked
    by installing `just-dna-compiler[compat]` into a fresh environment from the 0.10.0 tree: `import polars`
    loaded `_polars_runtime_compat`.

## 2. Compile a module

A spec is a directory: one `module_spec.yaml` header plus a CSV per table kind you use.
`apoe_epsilon` authors three (`haplotypes.csv`, `diplotypes.csv` and the licence table
`licensing.csv`) and carries the `resolution.csv` the enricher wrote for it.

```bash
uv run just-dna-compiler compile reference_examples/apoe_epsilon /tmp/apoe
```

```text
  warning: verification.json records 2 finding(s) across 1 check(s): dataset_currency (2 of 2). A finding is a disagreement between this module and a source, not a defect — the archive is the stale side often enough that this never fails a build. Read the record's `detail` for which rows, and record why the module is right in `provenance.json`'s `outranks` where it is.
compiled: /tmp/apoe
digest: sha256:1327bdd9a9578c3e2796dbd30c24e6dd2c6721f598872ca2c0bc404902497976
content_signature: sha256:343333b67741bec0315d0d43d599be24647ee8162c5baeabf322c62df3190133
resolution_mode: None  fully_resolved: True (over 0 variant row(s))
resolution_signature: sha256:a364d9708fcab92b3f436e898ef5b034c70bb718f98bc8c3fc28a8d0b5b980aa
```

Two digests, and they answer different questions. `digest` covers the emitted **bytes** — recompile
with a different parquet codec and it moves. `content_signature` covers the **claims** — it survives a
recompile, a column reordering and a compiler upgrade, and moves only when an authored value changes.
[Why did my digest move?](FAQ.md) is the long answer, and this module is a live case of it: in 0.8 the
example gained its licence table and the parquets gained columns (`vrs_id`, `resolution_loci`), so
`digest` is not the one 0.7 printed, in 0.11 the placement struct gained `dbsnp_history_release`, in 0.12
`rsid_status` and `fetched_at` (RM547), and in 0.14 the online re-verify re-derived its `resolution.csv` and
added a ClinVar-GKM licence row (RM652), so it moved again each time,
while `content_signature` is unchanged. Neither 0.15 nor 0.16 moved this module's `digest`. The third hash,
`resolution_signature`, covers the injected `resolution.csv` and is printed whenever the compile read
one.

What landed:

```text
/tmp/apoe/
├── haplotypes.parquet
├── diplotypes.parquet
├── sources.parquet
├── manifest.json
└── README.md
```

One parquet per table kind the module actually uses — a module never carries a foreign domain's
columns. `sources.parquet` is the compiled `licensing.csv`, under the old name it keeps for the whole
0.x line. `manifest.json` is the contract: identity, genome build, licence, stats, every file's
`sha256`, and the compiler's own warnings.

## 3. Verify it

```bash
uv run just-dna-compiler verify /tmp/apoe --no-require-marketplace
```

```text
verified: /tmp/apoe
digest: sha256:1327bdd9a9578c3e2796dbd30c24e6dd2c6721f598872ca2c0bc404902497976  files: 3
signature: absent
```

`verify` re-hashes every file, recomputes `artifact.digest` over the set, and — when you pin a key with
`--public-key` — checks the Ed25519 signature over that digest. It exits 1 on any failure, so it drops
straight into a download script.

!!! warning "`--no-require-marketplace` is not optional for a local build"

    `verify` defaults to demanding `compile_success` **and** `compiled_by=marketplace-server`, because
    its first caller was an install path that trusts one producer. A module you compiled yourself has
    `compiled_by: null` and fails with `VERIFY FAILED: compiled_by is None, expected 'marketplace-server'
    — untrusted`. That is the flag saying so, not a broken artifact.

## 4. Check a spec before compiling

`validate` runs every check `compile` runs, including the resolution step over the injected
`resolution.csv`, and writes nothing.

```bash
uv run just-dna-compiler validate reference_examples/apoe_epsilon
```

```text
  warning: verification.json records 2 finding(s) across 1 check(s): dataset_currency (2 of 2). A finding is a disagreement between this module and a source, not a defect — the archive is the stale side often enough that this never fails a build. Read the record's `detail` for which rows, and record why the module is right in `provenance.json`'s `outranks` where it is.
valid: reference_examples/apoe_epsilon
```

This module draws one warning, the same one `compile` printed: its verification record says the ClinVar
releases it was last checked against have since been superseded (the record's `detail` names both). A
warning is a report, never a repair: the compiler
tells you what it could not establish and carries the text into `manifest.json`'s
`compilation.warnings`, so a consumer sees the same sentence you did. The round trip below shows another.
`validate --strict` and `compile --strict` turn the ones about unresolved positions into a refusal
instead.

## Say which organism

Since 0.14 `module_spec.yaml` carries a `species:` line beside `genome_build`: the NCBI taxon id of the
organism the module annotates. `apoe_epsilon` states `species: 9606` (human), and
`just-dna-compiler scaffold` writes that line into every new header. A module without it still
compiles, but every `validate` and `compile` warns. On a scratch copy of the example with the line
deleted:

```bash
uv run just-dna-compiler validate ./apoe_epsilon
```

```text
  warning: module_spec.yaml: missing species. Add 'species: 9606' or the NCBI taxon id for your organism. If the module was closed, run 'close' again after the edit. A module published before 0.14 needs no edit because it already reads as human.
  warning: verification.json is stale: the attestation was computed over different module bytes (sha256:d57313eab7aa3a4b1b08048d7f8c353d8ac17d617ffc7fac374629ce280ea245 vs sha256:9761bf0c225c5f0da58c2d84fc09eaf6c7cee234f8130123f114525b379ca0d5) — the spec has been edited since this was written, so nothing here describes the rows being compiled. The manifest records no verification for this compile, which says nothing rather than claiming a pass. Re-run the checks to attest these bytes, and close the module again.
  warning: This module records no closure: nothing in it states that authoring is finished, so a consumer cannot tell a spec still being edited from one its author considers done. Run `just-dna-compiler close <spec-dir>` when the module is complete — closing is a deliberate act, it is never stamped by a passing check, and editing any authored file afterwards drops the closure again. Compiling without one is a warning today; requiring it is filed for 1.0 (RM73).
valid: apoe_epsilon
```

The first warning is the one about the species. The other two follow from the edit itself: deleting
the line changed the authored bytes, so the verification record no longer describes them and the
closure was dropped. That is why the species warning says to run `close` again. Adding the line back
for a human module changes neither hash: compiled without it, this copy prints the same `digest` and
`content_signature` as in step 2, because an absent species and `9606` hash alike. Any other taxon id
is part of `content_signature`. A module for another organism states its own id and an assembly of
that organism; [Compile a module](COMPILING.md#say-which-organism-since-014) walks through a dog
module. Since 0.15 the enricher refuses to run on a module that leaves `species:` out while its
`genome_build` names another organism's assembly; that page shows the refusal too.

## Round-tripping

A compiled artifact reverses back into the authored spec, and recompiling reproduces it:

```bash
uv run just-dna-compiler reverse /tmp/apoe /tmp/apoe-spec
```

```text
The source artifact carries a verification attestation (RM45) with a closure (RM73) and the reversed spec will carry neither: the checks were put by the enricher, against sources this tier does not reach, and the record is bound to authored bytes reverse is re-emitting. Re-run the enricher on /tmp/apoe-spec to re-attest, and close it yourself — reverse holds no authority to declare someone else's authoring finished. Recompiling as-is produces a manifest with no `verification` block.
reversed: /tmp/apoe-spec
```

The round trip is lossless and idempotent, and tests pin it. One thing does not survive it, on purpose:
an authoring **closure** is an attestation about who finished the work, so `reverse` refuses to forge
one and says so at the time, as above. Recompiling the reversed spec gives back the same `digest`, and
the missing closure is the one warning:

```bash
uv run just-dna-compiler compile /tmp/apoe-spec /tmp/apoe-again
```

```text
  warning: This module records no closure: nothing in it states that authoring is finished, so a consumer cannot tell a spec still being edited from one its author considers done. Run `just-dna-compiler close <spec-dir>` when the module is complete — closing is a deliberate act, it is never stamped by a passing check, and editing any authored file afterwards drops the closure again. Compiling without one is a warning today; requiring it is filed for 1.0 (RM73).
compiled: /tmp/apoe-again
digest: sha256:1327bdd9a9578c3e2796dbd30c24e6dd2c6721f598872ca2c0bc404902497976
content_signature: sha256:343333b67741bec0315d0d43d599be24647ee8162c5baeabf322c62df3190133
resolution_mode: None  fully_resolved: True (over 0 variant row(s))
resolution_signature: sha256:a364d9708fcab92b3f436e898ef5b034c70bb718f98bc8c3fc28a8d0b5b980aa
```

## Where to go next

- **[Use a compiled module](CONSUMING.md)** — you have an artifact and want to query it.
- **[Compile a module](COMPILING.md)** — the flags, the gate, and what `--strict` refuses.
- **[Resolve, draft and enrich](ENRICHING.md)** — where `resolution.csv` comes from.
- **[What you can build](USE_CASES.md)** — case by case, what is enabled today and what is a gap.
