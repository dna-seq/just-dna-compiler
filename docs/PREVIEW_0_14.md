# 0.14 early preview — what to build your branch against now

**For just-dna-registry, just-module-creator and just-dna-lite. As of 2026-12-24.** Start a preview branch from this
page. 0.14 is not finished, so each surface is marked **on the branch** (install it now), **built, in review** (code
to it, a name may still move) or **not built** (do not start). The complete note is
[INTEGRATION_0_14](https://github.com/dna-seq/just-dna-compiler/blob/0.14/docs/INTEGRATION_0_14.md) on the `0.14`
branch; it comes to you at the last planned merge, and it wins wherever this page differs.

Report what breaks as you always do, through the compiler's correspondence seat. A report that arrives before the cut can
still change 0.14.

## 1. Install it

```toml
[tool.uv.sources]
just-dna-format   = { git = "https://github.com/dna-seq/just-dna-compiler", rev = "20068926f3c37ea357c2ca372a85fa4604c5d080", subdirectory = "schema" }
just-dna-compiler = { git = "https://github.com/dna-seq/just-dna-compiler", rev = "20068926f3c37ea357c2ca372a85fa4604c5d080", subdirectory = "compiler" }
just-dna-enricher = { git = "https://github.com/dna-seq/just-dna-compiler", rev = "20068926f3c37ea357c2ca372a85fa4604c5d080", subdirectory = "enricher" }
```

Pick the commit by what you need, and use the same one on all three lines:

| Commit | Holds |
| --- | --- |
| `20068926f3c37ea357c2ca372a85fa4604c5d080`, branch `0.14` | § 3's first table. No species. |
| `242dc2469e790cc89f9aa8cc45569d50ea106fc4`, branch `build/014-rm652` | The same, plus species, builds and chromosomes (§ 2, items 1 to 7 and 9). **Start here.** |
| `29e8eb900581f7e5a66ff09cb2e8b1c83f3bc51f`, branch `build/014-rm667` | A slightly older round of the species work, plus the enricher's refusal of non-human modules (§ 2, item 8). It lacks the `dbsnp_history` compare text. |

- Use them on a preview branch only. Never publish a release with these lines in it.
- **All three commits report version `0.13.0`**, on purpose: a `>=0.13.0,<0.14` pin accepts them unchanged. Over a lock at
  0.13.1 they install as a step back, may pull a package that depends on 0.13.1 back with them, and do not resolve under
  `>=0.13.1`. No version check can tell a preview from the release, so test for the name you need.
- On 2026-12-24 each commit resolved from GitHub under `~=0.13.0` and `>=0.13.0,<0.14`. The build branches are still in
  review and will move; a pinned commit will not.

## 2. The change everyone meets: a module names its species and its build

*Built, in review (RM652, RM666, RM667). Checked by compiling a dog module and a human one with this code.*

```yaml
species: 9615                             # NCBI taxon id, an integer
species_name: Canis lupus familiaris      # optional label, a scientific name; "dog" is refused
genome_build: ROS_Cfam_1.0
```

The manifest carries the same three keys at its root.

1. **Read the species through `just_dna_format.manifest.module_species(manifest)`**, never the raw key. It returns
   `species` and a `source`:

    | `source` | When | `species` |
    | --- | --- | --- |
    | `stated` | the module names it | that taxon |
    | `pre_0_14_default` | not named, compiled before 0.14 | 9606, human, whatever the build says |
    | `genome_build` | not named, compiled by 0.14, a build we know | that build's taxon |
    | `unknown` | not named, compiled by 0.14, any other build | `None`: match nothing |

2. **Every module published before 0.14 is human** and needs no edit.
3. **Leaving either key out still compiles, with a warning** (`missing_species`, `missing_genome_build`; a build outside
   the table gives `unknown_genome_build`). One exception: a stated
   non-human species with no `genome_build` is refused, since the build would default to the human GRCh38; the error's
   words get better before the cut (RM679). **A 0.13 reader refuses a manifest carrying any of these codes.** So a human
   module compiled by 0.14 without `species: 9606` cannot be read by 0.13, and the same module stating it can. State the
   species in everything you write, and upgrade the format package wherever you read, before you compile with 0.14.
4. **A 0.13 reader accepts a dog module and drops the species without a word.** Do not serve a non-human module to a
   client older than 0.14.
5. **On a preview build, always state the species.** The compiler still stamps itself 0.13.0, so an unstated dog module
   reads as `pre_0_14_default`, human.
6. **`artifact.digest` does not tell species or builds apart**: the same rows with and without `species: 9615` gave one
   digest, and so did the same rows on `mRatBN7.2` and on `T2T-CHM13`. The `content_signature` differs in both cases. Stating `9606` leaves the signature alone.
7. **Chromosomes follow the build.** Dog `32` and cat `A1` are accepted on their own builds and still refused on a human
   one. Known builds, spelled exactly (`just_dna_format.spelling.ASSEMBLIES`): human `GRCh38`, `GRCh37`, `T2T-CHM13` (`T2T-CHM13v2.0` is unknown
   at these commits and known at the cut, RM679); dog
   `ROS_Cfam_1.0`, `UU_Cfam_GSD_1.0`, `CanFam3.1`; cat `F.catus_Fca126_mat1.0`, `Felis_catus_9.0`; cow `ARS-UCD2.0`,
   `ARS-UCD1.2`, `UMD3.1`; horse `EquCab3.0`, `EquCab2.0`; mouse `GRCm39`, `GRCm38`.
8. **The enricher refuses a stated non-human species** on every pass whose source is human only, with
   `pass_species.SpeciesMismatch` (a `ValueError`; do not retry it). On a dog module only the literature pass runs, so
   its author states coordinates and evidence by hand. `require_species(spec_dir, pass_name=…)` asks beforehand.
9. **Adding `species` to a closed module reopens it**: run `just-dna-compiler close` again.

A real example to test with: `FGF5` C95F, long hair in dogs, rs851828354, `ROS_Cfam_1.0` `32:4533621 G>T`, PMID 16879338.

## 3. The other surfaces

**On the branch**, at the commit in § 1:

| Surface | What it means for you |
| --- | --- |
| Rules in `meta.csv` (RM28, RM587): `rule_set`, `rule_rank`, `otherwise`, `min_count`, `phase` | They compile to a **new optional file, `meta_rules.parquet`**, never into `meta.parquet`. Evaluate with `meta.evaluate_rule`, `meta.in_trans` and `meta.evaluate_rules`; `None` means withhold. |
| `call_floor` (RM653) | Below this probability a model names no class. The `meta.parquet` column exists only when a row states it. |
| Closed lists: warning code `meta_count_unreachable`, phase `trans` | A 0.13 reader refuses a file carrying either. |
| `EnrichmentResult.spellable_deletions` (RM656), `RsidStatus.replayed` (RM633) | The deletions `enrich` could spell out, as records; whether a dbSNP answer was asked live. |
| `CacheLane.licence_sources` (RM583), `download.published_release(lane)` and `CacheFileVerification.cause` (RM628), the `dbsnp_history` compare text (RM647) | For a host that serves or verifies lanes. |
| `draft-model-terms --packed`, `--class-column`, `--reference-class`, `--class-sign` (RM626, RM620) | Estimates printed with their interval, and multi-class models. |

**Built, in review.** The names below are read off the build branches and are not usable at the
commits in § 1; `unplaced_mirrored_genotype`, for one, is on none of them:

| Surface | What it means for you |
| --- | --- |
| New drug-response rows for deletions such as CFTR F508del (RM533), warning code `unplaced_mirrored_genotype` (RM673) | **Compare `ref` as well as the genotype, and never match a row without a position on rsID and genotype.** Otherwise a person without the deletion can read as having two copies. The code marks a module holding such rows. |
| `check_variant_impact(declared_use=…)`, `--use` (RM668, RM672), `VariantImpactResult.sides` (RM658) | The Atlas is asked only under a declared `non_commercial` use; undeclared, an allele across the threshold stays `straddles`. `sides` gives each allele's answer. |
| `gwas_summary_stats.csv` and `.parquet` (RM609) | A new optional derived table, one row per study and variant. |
| `literature.csv` `quote_source=supplement` (RM496) | A new closed member: a 0.13 reader refuses the row. |
| `Compilation.diplotype_pairs` (RM594), `VerificationRecord.missing_ref_count` (RM592) | The second makes a 0.13 format refuse the verification record. |
| `enrich(pgs_file=…, max_score_terms=…)`, the `pgs` lane, `ScoreReport.source` (RM551, RM552, RM574) | Bound scores work offline. |
| `CpicRecommendation.activity_score` is text or `None` (RM642); more CPIC names drafted, skip messages reworded (RM625); `ExpressionError.result` (RM665) | Remove any lookup by gene on the score, and any match on the old skip text. |

**Not built.** Nothing to code against yet: GTEx tissue expression (RM555), the offline GWAS Catalog lane and drafting by
gene or trait (RM607, RM608), open positions of a haplotype (RM669), phase-confusable pairs in the manifest (RM266), codes
on errors (RM378).

## 4. What to do, by repository

### just-dna-registry

1. Upgrade the format package on **every** server and client before any server compiles with 0.14 (§ 2.3).
2. Take the species from `module_species`, show it with the build, and make it a filter. Tell duplicates apart by
   `content_signature`, not `artifact.digest` (§ 2.6).
3. Withhold a non-human module from a client older than 0.14 (§ 2.4). Return `SpeciesMismatch` as the caller's error.
4. Store, serve and verify the new optional files: `meta_rules.parquet`, then `gwas_summary_stats.parquet`.
5. Pass the caller's declaration to `/check?variant_impact=` as `declared_use`, never one of your own.

### just-module-creator

1. Ask for species and build when a module is created, and write `species` and `genome_build` every time, `9606` and the
   build for a human one (§ 2.3).
2. For a non-human module, do not offer the human-only passes; ask `require_species` and show its reason.
3. Offer the builds by their exact spelling, from `spelling.ASSEMBLIES`.
4. Run `close` again after adding a species to a closed module.
5. Offer rule rows in `meta.csv`, and `--use` on the variant impact check.

### just-dna-lite

1. Call `module_species`. Your `module_requirement` reads the integer id since `4c9c01b`, but where no species is stated it
   answers human for any build. That is right for a pre-0.14 module and wrong for a 0.14 one on `ROS_Cfam_1.0`.
2. Match a module only against a genome of the same species **and** build; where the species is unknown, match nothing.
3. Compare `ref` when you join `pharm_variants.parquet`, and drop the rsID and genotype fallback for a row with no
   position.
4. Read `meta_rules.parquet` for combination findings: ordinary readers of `meta.parquet` do not see those rows.
5. Your list has rat and zebrafish; the format's table does not. Such a module can state its species, but its build gives
   `unknown_genome_build` and only human-style chromosomes pass. Tell us if you need either.
