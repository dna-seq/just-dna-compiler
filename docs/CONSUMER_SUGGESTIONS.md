# Consumer suggestions

Field notes from consumers adopting the libraries — **the open ones**. An item answered with a
`**Status —**` reply moves to [CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md),
which carries an index of every one and where it landed; the runbook for answering them is
[CONSUMER_TRIAGE_LOOP.md](CONSUMER_TRIAGE_LOOP.md).

**This file is the inbox, so an empty one means nothing is owed** — which is the property the split
exists for, and the reason answered items do not stay here.

## The next item is S129

**Claim ids from here, never from what this file shows.** S1–S127 are all answered and live in the
history file, so an empty inbox says nothing about how many ids are taken — number from the corpus, or
the next report is a second S1. The number is computed rather than remembered:

```
python3 .claude/triage-state.py --next        # scans this file AND the history file
```

It reads this file's path from `.blueprints.toml`'s `[triage]` table. The pinned number above is the
answer when you cannot run it.

Ids are never reused, including for an item answered as a non-issue: the reply is part of the record and
a recycled id would collide with it.

## Everything before S30

S1–S29 are all answered, as of 2026-08-16 — see
[CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md), whose contents list is the one-line
summary of every one. Seven spawned roadmap items — **RM43**, **RM44**, **RM45**, **RM46**, **RM47**,
**RM48**, **RM49** — and all seven shipped in 0.6.0, RM44 and RM49 on 2026-08-12 and the rest with the
design round on 2026-08-13; **S29** spawned **RM80**, shipped 2026-08-16. [RM_TOC.md](RM_TOC.md) is the index for that half and carries their status. The distinction the sentence was written for still holds:
*answered* means a consumer has a reply, never that the work is finished.

**Answered is not installable, and this is the standing rule for every reply in both files (S34).**
A reply that says "shipped in the tree" means the code and tests are committed, never that a consumer
can `pip install` it — check [CHANGELOG.md](CHANGELOG.md) for whether the version it names has actually
been cut. S25 and S26 were the first replies to carry that state; everything labelled 0.6.0 sat in it
until **2026-08-17, when 0.6.0 was cut and tagged `v0.6.0`** across all three packages. Tagged is still
not installed — publishing is a separate step and the maintainer's call — so the rule is unchanged and
only the example moved. S34 is here because a document of ours presented a table of 0.6 fields as
"also shipped since you last synced", and a consumer spent an afternoon looking for fields no version
they could install has. Write the version, and write whether it was cut.

## Adding one

Append a `## Sn — <what happened>` section with the id above. Write the report, not a request: what you
ran, what you expected, what happened, and what you did about it meanwhile. A candidate fix is welcome
and so is a reason a candidate is wrong — several of the answers in the history file are shaped entirely
by a reporter's argument against their own first option.

Prose is left byte-for-byte when it is answered and when it is moved, so it stays the record of what was
observed rather than of what was decided.

---

## S221 — a haplotype site with no `ref` makes nearly every diplotype of its gene unreachable, and enrich, compile and check all read green

*From just-module-creator, 2026-12-20. Our tracking id is `F285`. Reported to us by a module author
(our issue dna-seq/just-module-creator#9); reproduced by our lead and re-run by this seat. Follows on from
**S127** (RM340), whose row-level split of `source="authored"` was not taken; this is what that split
costs one level down.*

**What we ran.** Installed format, compiler and enricher **0.11.0**. A CPIC module for CYP2C9 and SLCO1B1
(`draft_from_cpic`, curated), its `resolution.csv` deleted, then `enrich` and `compile --strict`.

- **Enrich:** success, `unresolved: []`, `resolved: 131`, `ref_checked: 121`, `ref_not_checked: null`.
  Ten `resolution.csv` rows end `status=resolved` with empty `ref` and `alts`: four coordinate-only
  (`source=authored`, no rsID), six with a live rsID and still no base (`source=cache`,
  `rsid_status=live`: rs2031306438, rs2493007059, rs1589405327, rs2492591664, rs2032054912, rs147665916).
  The author reports that deleting the ten rows and enriching again, from cache and live, gives them back exactly.
- **Compile, strict:** success. In `haplotypes.parquet`, CYP2C9 has 88 sites and **12 with a null `ref`**: the
  ten above, plus two indels whose authored start is not the VCF anchor: rs1304490498 (authored 94942213,
  resolution 94942205, `authored_event=undecided`) and rs9332131 (authored 94949283, resolution 94949281,
  expanded to two loci). Each compiled row keeps the authored start and a null `ref`.
- **What fires:** `VRS allele identity covers 205/215 … 10 allele(s): no ALT recorded`, which names no site,
  does not mention `ref` and names no haplotype. A "left exactly as authored" line for rs1304490498. rs9332131
  appears only in two "vrs_id could not be verified" lines; nothing says its start did not join its resolution
  row. `verification.json`'s `reference_allele` record reports `subjects: 121, findings: 0, skipped: null`, so
  the ten resolved rows with no base are in no count. Our offline `registry_check` (strict) gives `valid: true`,
  `errors: []`; its one blocking line is the copy's name not matching its folder, unrelated.

**What that means under your own rule.** TABLES.md § haplotypes.csv (S118): a haplotype carries `ref` at any
site of its gene it does not list. With `ref` null that reading has nothing to give, so every haplotype not
listing all twelve sites cannot be placed. Read off the compiled artifact (script below):

| gene | sites | null `ref` | alleles placeable | distinct diplotype pairs reachable |
|---|---|---|---|---|
| CYP2C9 | 88 | 12 | 1 of 93 (`*1`) | **1 of 2,850** (`*1/*1`) |
| SLCO1B1 | 35 | 0 | 47 of 47 | 741 of 741 |

A smaller control: our reference example `cyp2c19_star_alleles` (CPIC-drafted) reaches 595 of 595 pairs and
compiles with no warnings; add one invented coordinate-only site to `*2` and it reaches **1 of 595**, with the
same green run (there `reference_allele` reports `subjects: 35, findings: 0` over 36 rows).

A genome reading reference everywhere gets the usual phenotype; every other genome gets no call at all, and
nothing in the build says so.

**What would catch it, by tier.**

1. **Enricher: count and name the rows left without a reference base.** `ref_checked` is the denominator of the
   compared rows; nothing counts the ones with none, so "priced" and "could not price" read the same. A counter
   and a list beside `ref_checked` (null when nothing counted, per your None-means-unchecked rule) would do it,
   split as S127 asked: no rsID ever (permanent) against an rsID the lane lacks (a newer lane cures it).
   *A question, not an ask:* for a coordinate-only single-base site, the reference base is a fact of the
   assembly the run already reads (seqrepo). Is filling `ref` from it in scope? Our author is explicit that
   they do not want invented bases; a base read from the reference is not invented, but the event's length is
   not known without an ALT. Your call.
2. **Compiler: a warning when a `haplotypes.csv` site has a null `ref` and some haplotype of the gene does not
   list it**, saying how many haplotypes and diplotypes become unplaceable under the S118 rule. **This is not
   S118's declined warning**: that was about differing site sets, which are the norm. This is a site where the
   documented rule cannot apply. It should also cover the indel case: a compiled row whose start did not join
   its resolution row gets a null `ref` silently (rs9332131).
3. **Compiler stat, the stronger form:** reachable diplotypes, distinct pairs whose two alleles are both
   placeable with the `ref` the artifact carries. The rule is yours, so the count belongs beside it. Our reading
   of it, offered as the tool (20 lines, polars over the compiled `haplotypes.parquet` and `diplotypes.parquet`):

   ```python
   null = {(r["gene"], r["chrom"], r["start"]) for r in h.filter(pl.col("ref").is_null()).iter_rows(named=True)}
   listed = {}
   for r in h.iter_rows(named=True): listed.setdefault((r["gene"], r["haplotype_name"]), set()).add((r["gene"], r["chrom"], r["start"]))
   pairs = d.select("gene", "haplotype_a", "haplotype_b").unique()
   names = {(g, a) for g, a, _ in pairs.iter_rows()} | {(g, b) for g, _, b in pairs.iter_rows()} | set(listed)
   ok = {n for n in names if {s for s in null if s[0] == n[0]} <= listed.get(n, set())}
   reach = [p for p in pairs.iter_rows() if (p[0], p[1]) in ok and (p[0], p[2]) in ok]
   ```

**What we do meanwhile.** Our `audit_module` will name the null-`ref` sites from `resolution.csv` as a decision
for the author (our RM155); it writes nothing. We do not fill `ref`. The module's files and the tool answers are
kept on our side and can be sent whole.
