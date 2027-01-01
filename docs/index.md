# just-dna-format

A **just-dna annotation module** is a small, self-describing bundle of lookup tables: which variants
matter, what each one means, where the claim came from, and who may redistribute it. This site
documents the format those modules are written in, the compiler that turns an authored spec into a
verifiable artifact, and the network tier that fills in what an author could not know by hand.

A module carries **annotation only** — tables and bounded rules. It holds nothing about
the genome being annotated: no genotype under test and no measured value. The consumer supplies the
measurement at query time. Published reference data about a cohort, a group or a reference person is annotation.

## Pick the tier you need

Three packages, published from one workspace, each depending inward. Install the smallest one that
answers your question.

| I want to… | Install | Weight |
|---|---|---|
| Read a compiled module, check its digest, verify a signature | `just-dna-format` | pydantic + cryptography |
| Compile a spec into an artifact, or reverse one back | `just-dna-compiler` | + polars, pyyaml, typer |
| Resolve coordinates, draft rows from a source, publish | `just-dna-enricher` | + httpx, huggingface-hub, duckdb, … |

```bash
uv add just-dna-format        # or just-dna-compiler, or just-dna-enricher
```

Only on a server whose CPU lacks AVX2, add the `compat` extra (`just-dna-compiler[compat]`,
`just-dna-enricher[compat]`), which installs polars' slower compatibility runtime.

`just-dna-compiler` pulls `just-dna-format`; `just-dna-enricher` pulls both. Nothing below the
enricher ever reaches the network, so a verify-only client stays light and a compile is reproducible
offline.

## Start here

<div class="grid cards" markdown>

-   **[Install and first run](GETTING_STARTED.md)**

    Compile a real module and verify it, in four commands.

-   **[Use a compiled module](CONSUMING.md)**

    What is inside the artifact, how to verify it, and how to join it against a genotype.

-   **[Compile a module](COMPILING.md)**

    Spec directory in, parquet plus `manifest.json` out — and what `--strict` refuses.

-   **[Resolve, draft and enrich](ENRICHING.md)**

    Where coordinates come from, how a source becomes draft rows, and what the checks report.

</div>

Coming from 0.15? [Integrating 0.16](INTEGRATION_0_16.md) lists what changed, surface by surface, with a
list per kind of consumer. Still on 0.14? Read [Integrating 0.15](history/INTEGRATION_0_15.md) first, on 0.13
[Integrating 0.14](history/INTEGRATION_0_14.md) before that, on 0.12
[Integrating 0.13](history/INTEGRATION_0_13.md) before that, on 0.11
[Integrating 0.12](history/INTEGRATION_0_12.md) before that, on 0.10
[Integrating 0.11](history/INTEGRATION_0_11.md) before that, on 0.9
[Integrating 0.10](history/INTEGRATION_0_10.md) before that, on 0.8
[Integrating 0.9](history/INTEGRATION_0_9.md) before that, and on 0.7 [Integrating 0.8](history/INTEGRATION_0_8.md).

## Authoring a module

Writing a module from scratch is a separate tool: **`just-module-creator`**, whose `/create-module`
skill walks the scaffold → draft → curate → enrich → compile → publish stages against these packages.
This site documents the *format* those stages target.

To learn by copying, [`reference_examples/`](https://github.com/dna-seq/just-dna-compiler/tree/main/reference_examples)
collects worked modules — star alleles, repeat expansions, mitochondrial heteroplasmy, a PAR boundary,
a GRCh37 build, an ancestry reference panel — each with a README naming the case it exercises.

## See it work

```bash
git clone https://github.com/dna-seq/just-dna-compiler && cd just-dna-compiler
uv run just-dna-compiler compile reference_examples/apoe_epsilon /tmp/apoe
uv run just-dna-compiler verify /tmp/apoe --no-require-marketplace
```

That reads a YAML header plus `haplotypes.csv`, `diplotypes.csv` and `licensing.csv`, the injected
`resolution.csv` and the enricher's `verification.json`, and writes three parquet files (one per table,
`sources.parquet` for the licence table) and a `manifest.json` carrying the digests. The
[walkthrough](GETTING_STARTED.md) explains each line.
