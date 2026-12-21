"""Does a conclusion register name a genotype other than its own row's? (RM279, RM474)

`conclusion` is required free text, and nothing compared it with the other cells on its row, so a
module whose `C/C` and `A/A` conclusions were swapped compiled green under `--strict`. This reads the
one thing in the prose that can be checked without a source: a two-allele genotype spelled with the
bases the module itself states at that locus.

**The rule, and why each restriction is there.** A row is named when its conclusion spells one or more
genotypes built from the locus's own alleles and **never** its own. Each narrowing below removed a
measured false positive and nothing else, over 653,706 diploid rows (the six curated v1 ports the
reporter measured, `reference_examples/`, and the registry's cardio, cancer and pathogenic modules):

* **Only the locus's own bases.** The alleles are the union over every row at the locus (its
  genotypes, `ref`, `alts`), so *"(TG) levels"* on a C/T locus is not a genotype.
* **Never its own genotype, rather than any other one.** A correct row saying *"AA is protective, AC
  carriers less so"* names its neighbour too; the looser reading fired 24 times at about 40%.
* **Not straight after an rsID.** *"rs1042718 (C/A)"* spells the site's alleles, not a genotype.
* **Not after the word `haplotype`.** *"the haplotype CC of rs3758391 and rs4746720"* spans two sites.
* **Not the row's own `gene`.** ClinVar-templated rows read *"variant in TG"*.
* **Not a comparison group, as another genotype (S234).** *"Here you are compared with people who carry
  G/G"* names the baseline the row's figure is measured against. A token that comparison language
  (`compared with`/`to`, `relative to`, `versus`, `vs`, `than`) introduces earlier in its clause, within
  `_BASELINE_LOOKBACK`, is never an *other* genotype, but it still counts as the row naming *itself*:
  *"rather than in CC homozygotes"* on a `C/C` row is that row's own genotype, and dropping it outright
  flagged the row (longevitymap `rs1800795`). Measured over 874,939 rows (the reference examples and
  the nine v1 ports): the same 10 findings before and after, and the reporter's 24 quiet.

What was left fired 10 times, and all 10 were real (the swapped pair, text copied from the next row,
and a strand-mixed pair). Case-sensitive on purpose: prose writes genotypes in capitals, and `ag` or
`at` in a sentence is a word.

It reports and never repairs: the conclusion may be right and the genotype wrong, and only the author
knows which (`@refutation-withholds`).
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from just_dna_format.alleles import GENOTYPE_SEPARATORS, split_genotype
from just_dna_format.base import ConclusionRegisters
from just_dna_format.spec import VariantRow

_BASES = frozenset("ACGT")
_REGISTER_FIELDS = ("conclusion", *ConclusionRegisters.model_fields)

#: Two bases, bare or joined by a genotype separator, standing alone — `GG-carriers` and `(TT)`
#: qualify, `-174GG` and `rs123A` do not. The separators are the leaf's, never a copy of them.
_GENOTYPE_TOKEN: re.Pattern[str] = re.compile(
    rf"(?<![A-Za-z0-9])([ACGT])[{re.escape(GENOTYPE_SEPARATORS)}]?([ACGT])(?![A-Za-z0-9])"
)

#: How far back the two context exclusions look: far enough for `rs1042718 (` and
#: `the haplotype `, short enough not to reach a previous clause.
_LOOKBACK = 24
_AFTER_RSID: re.Pattern[str] = re.compile(r"rs\d+\s*[(/]?\s*$", re.IGNORECASE)

#: Comparison language that introduces a baseline genotype, read back to the start of the token's clause
#: (S234). `against` is left out: "protects against" introduces no comparison group.
_COMPARISON: re.Pattern[str] = re.compile(
    r"\b(?:compared (?:with|to)|relative to|versus|vs\.?|than)\b[^.;:!?]*$", re.IGNORECASE
)
#: Far enough for "Here you are compared with people who carry ", which `_LOOKBACK` does not reach.
_BASELINE_LOOKBACK = 64


@dataclass(frozen=True)
class ConclusionMismatch:
    """One register whose wording names genotypes at its locus and never its row's own.

    `named` holds the genotypes as sorted base pairs (`AG`), and `named_rows` the indices of the other
    rows at the locus carrying one of them — which is how a swapped pair shows up as two findings
    pointing at each other."""

    row: int
    genotype: str
    named: tuple[str, ...]
    named_rows: tuple[int, ...]
    register: str = "conclusion"


def _locus(row: VariantRow) -> tuple[str, ...]:
    if row.rsid:
        return (row.rsid,)
    return (str(row.chrom), str(row.start))


def _pair(genotype: str) -> str | None:
    alleles = split_genotype(genotype)
    if len(alleles) != 2 or not all(a.upper() in _BASES for a in alleles):
        return None
    return "".join(sorted(a.upper() for a in alleles))


def _named_genotypes(text: str, alleles: frozenset[str], genes: set[str]) -> tuple[set[str], set[str]]:
    """Every genotype the text names, and those it names only as a comparison group (S234)."""
    named: set[str] = set()
    baselines: set[str] = set()
    others: set[str] = set()
    for match in _GENOTYPE_TOKEN.finditer(text):
        first, second = match.group(1), match.group(2)
        if first not in alleles or second not in alleles:
            continue
        before = text[max(0, match.start() - _LOOKBACK) : match.start()]
        if _AFTER_RSID.search(before) or "haplotype" in before.lower():
            continue
        if match.group(0) in genes:
            continue
        pair = "".join(sorted((first, second)))
        named.add(pair)
        clause = text[max(0, match.start() - _BASELINE_LOOKBACK) : match.start()]
        (baselines if _COMPARISON.search(clause) else others).add(pair)
    return named, baselines - others


def conclusion_genotype_mismatches(rows: Sequence[VariantRow | None]) -> list[ConclusionMismatch]:
    """Every mismatching cell in row order, detailed conclusion first and then RM302's registers.

    `None` entries (rows that failed validation) keep their index and are skipped, so a caller's row
    numbers stay the caller's. Only two-base diploid genotypes are judged; a haploid or symbolic row
    has no two-letter spelling to be confused with."""
    alleles: dict[tuple[str, ...], set[str]] = {}
    pairs: dict[tuple[str, ...], dict[str, list[int]]] = {}
    for index, row in enumerate(rows):
        if row is None:
            continue
        locus = _locus(row)
        bases = alleles.setdefault(locus, set())
        for allele in split_genotype(row.genotype):
            bases.add(allele.upper())
        for allele in (row.ref or "", *(row.alts or "").split(",")):
            bases.add(allele.strip().upper())
        pair = _pair(row.genotype)
        if pair is not None:
            pairs.setdefault(locus, {}).setdefault(pair, []).append(index)

    found: list[ConclusionMismatch] = []
    for index, row in enumerate(rows):
        if row is None:
            continue
        own = _pair(row.genotype)
        if own is None:
            continue
        locus = _locus(row)
        locus_bases = frozenset(alleles[locus] & _BASES)
        genes = {g.strip() for g in re.split(r"[,;|]", row.gene or "") if g.strip()}
        for register in _REGISTER_FIELDS:
            text = getattr(row, register)
            if not text:
                continue
            named, baselines = _named_genotypes(text, locus_bases, genes)
            if own in named:
                continue
            named -= baselines
            if not named:
                continue
            others = sorted(i for pair in named for i in pairs[locus].get(pair, []) if i != index)
            found.append(
                ConclusionMismatch(index, row.genotype, tuple(sorted(named)), tuple(others), register)
            )
    return found
