"""One comparison rule per kind of value (RM363, `@one-normalizer-two-spellings`).

A gene symbol, a drug name, a DOI and a chromosome are each written more than one way by the people and
sources that fill a module, and each is compared or keyed in more than one place. The defect this module
exists to prevent is the second place comparing by a different rule than the first: the 0.8 audit found
`Apoe` matched as APOE by the PGx duplicate checks and missed by the meta-table's expansion, `chr12`
folded to `12` on `variants.csv` and kept on `studies.csv`, and a DOI ending in `.` read as one citation
by the literature pass and as two by the duplicate-citation check.

Two shapes, and which one a kind takes is decided by what it already did:

- **Folded on input** — `chrom`. `VariantRow` has stored the member (`12`, `MT`) since 0.5, and every
  coordinate key is built from the stored cell, so every model declaring `chrom` declares it as
  `ChromCell` and stores the member too. Only a spelling of a primary-assembly contig is folded; any other
  value is kept as written, so a model that never refused a scaffold still does not (Principle 3) and
  `VariantRow`'s refusal still quotes what the author wrote.
- **Compared through a key, stored verbatim** — `gene`, `drug`, `doi`. What a cell says is the author's
  (`@verbatim-except-order`); what two cells are compared by is `comparison_key`, looked up by column
  name in `COMPARISON_KEYS`. A test walks every model and asserts the set of fields of these kinds equals
  the registry, and an AST walk asserts no site compares one raw.

`trait_efo_id` (`EFO_0004340` / `EFO:0004340`), haplotype and allele names, `sex` (a closed vocabulary,
stored as its member) and rsIDs (`^rs\\d+$`, one spelling) are compared verbatim everywhere: one rule each,
not two, so none is an instance of the class.

Format tier: imports only `vrs`, so every model module can import it.
"""

import re
from collections.abc import Callable, Iterable, Mapping
from typing import Annotated, NamedTuple

from pydantic import AfterValidator

from just_dna_format.vrs import normalize_chrom

#: The human primary-assembly contigs a `chrom` cell may name, as stored (`chr`-less, `MT` for the mitochondrion).
VALID_CHROMOSOMES: frozenset[str] = frozenset({str(i) for i in range(1, 23)} | {"X", "Y", "MT"})


class Assembly(NamedTuple):
    """A taxon and its accepted variant contigs, with the NCBI accession for a recorded report."""

    taxon: int
    contigs: frozenset[str]
    accession: str | None = None
    same_as: str | None = None


def _numbered(last: int, *extra: str) -> frozenset[str]:
    return frozenset(str(i) for i in range(1, last + 1)).union({"X", "MT"}, extra)


# NCBI Datasets v2 assembled molecules, 2026-12-24. MT is accepted even when absent
# from the report. Y, in contrast, depends on the assembly even within a species.
_CAT = frozenset(
    [
        "A1",
        "A2",
        "A3",
        "B1",
        "B2",
        "B3",
        "B4",
        "C1",
        "C2",
        "D1",
        "D2",
        "D3",
        "D4",
        "E1",
        "E2",
        "E3",
        "F1",
        "F2",
        "X",
        "MT",
    ]
)

#: Scientific names by NCBI taxon id: each taxon's scientific name and those of its NCBI
#: `synonym` names that fit the `species_name` grammar, read from NCBI Taxonomy (efetch,
#: 2026-12-24). Only an exact match is evidence against a different id. A parent taxon
#: (e.g. Canis lupus) is not a synonym for its subspecies.
SPECIES_NAMES: Mapping[int, frozenset[str]] = {
    9606: frozenset({"Homo sapiens"}),
    9615: frozenset(
        {
            "Canis lupus familiaris",
            "Canis familiaris",
            "Canis borealis",
            "Canis canis",
            "Canis domesticus",
            "Canis lupus borealis",
        }
    ),
    9685: frozenset({"Felis catus", "Felis domesticus", "Felis silvestris catus"}),
    9913: frozenset({"Bos taurus", "Bos bovis", "Bos primigenius taurus"}),
    9796: frozenset({"Equus caballus", "Equus ferus caballus"}),
    10090: frozenset({"Mus musculus"}),
}

#: Exact assembly spellings, independent of reference lookup support. Human builds keep
#: the historical chromosome set even where a particular assembly omits a molecule.
ASSEMBLIES: Mapping[str, Assembly] = {
    "GRCh38": Assembly(9606, VALID_CHROMOSOMES),
    "GRCh37": Assembly(9606, VALID_CHROMOSOMES),
    "T2T-CHM13": Assembly(9606, VALID_CHROMOSOMES),
    "T2T-CHM13v2.0": Assembly(9606, VALID_CHROMOSOMES, same_as="T2T-CHM13"),
    "ROS_Cfam_1.0": Assembly(9615, _numbered(38, "Y"), "GCA_014441545.1"),
    "UU_Cfam_GSD_1.0": Assembly(9615, _numbered(38), "GCA_011100685.1"),
    "CanFam3.1": Assembly(9615, _numbered(38), "GCF_000002285.3"),
    "F.catus_Fca126_mat1.0": Assembly(9685, _CAT, "GCA_018350175.1"),
    "Felis_catus_9.0": Assembly(9685, _CAT, "GCF_000181335.3"),
    "ARS-UCD2.0": Assembly(9913, _numbered(29, "Y"), "GCA_002263795.4"),
    "ARS-UCD1.2": Assembly(9913, _numbered(29), "GCF_002263795.1"),
    "UMD3.1": Assembly(9913, _numbered(29), "GCF_000003055.6"),
    "EquCab3.0": Assembly(9796, _numbered(31), "GCA_002863925.1"),
    "EquCab2.0": Assembly(9796, _numbered(31), "GCF_000002305.2"),
    "GRCm39": Assembly(10090, _numbered(19, "Y"), "GCA_000001635.9"),
    "GRCm38": Assembly(10090, _numbered(19, "Y"), "GCF_000001635.26"),
}


def module_taxon(species: int | None, genome_build: str | None) -> int | None:
    """Return the stated NCBI taxon, else the exact assembly's taxon, else unknown."""
    if species is not None:
        return species
    assembly = ASSEMBLIES.get(genome_build) if genome_build is not None else None
    return assembly.taxon if assembly is not None else None


# The human-only producers live in the network tier. Its registry test holds the two
# sets equal without making format import it. Ensembl also places animal variants,
# distinguished by the assembly on the resolution row itself.
_HUMAN = frozenset({9606})

#: Licence source to the taxa covered by its derived facts. None leaves coverage open.
SOURCE_TAXA: Mapping[str, frozenset[int] | None] = {
    "alphagenome_atlas": _HUMAN,
    "civic": _HUMAN,
    "clingen": _HUMAN,
    "clinvar": _HUMAN,
    "dbsnp": _HUMAN,
    "ensembl": _HUMAN,
    "europepmc": None,
    "gencc": _HUMAN,
    "gnomad": _HUMAN,
    "gwas_catalog": _HUMAN,
    "opentargets": _HUMAN,
    "pgs_catalog": _HUMAN,
    "pubmed": None,
    "pubmind": _HUMAN,
    "strchive": _HUMAN,
}


def source_taxa(source: str, *, placement_build: str | None = None) -> frozenset[int] | None:
    """Look up a licence source, including per-score and per-study ids and Ensembl placements."""
    if source == "ensembl" and placement_build is not None:
        taxon = module_taxon(None, placement_build)
        return frozenset({taxon}) if taxon is not None else None
    # Only these licensed families issue per-record identifiers. An arbitrary
    # suffix on a known name remains an unknown source.
    if re.fullmatch(r"pgs_catalog:PGS[0-9]+|gwas_catalog:GCST[0-9]+", source):
        source = source.partition(":")[0]
    return SOURCE_TAXA.get(source)


#: Row-level vocabulary before the module supplies its assembly.
ASSEMBLY_CONTIGS: frozenset[str] = frozenset(c for a in ASSEMBLIES.values() for c in a.contigs)

#: A DOI is `10.<registrant>/<suffix>` (Crockford/Handle grammar). Real sources present it bare
#: (`10.1234/abc.def`) or wrapped in a URL (`https://doi.org/10.1234/abc`); a cell carrying one token is
#: accepted and kept verbatim, mirroring the PMID contract. Wider than a PMID: it also covers
#: preprints/books/datasets with no PubMed id (docs/USE_CASES.md §4a, RM11).
DOI_PATTERN: re.Pattern[str] = re.compile(r"10\.\d{4,9}/\S+")

#: Punctuation a DOI token picks up from the prose around it and never ends in.
_DOI_TRAILING = ".,;\"'"

#: A closer and its opener: trailing only when the token does not open it.
_DOI_CLOSERS: dict[str, str] = {")": "(", "]": "[", ">": "<"}


def fold_chrom(value: str | None) -> str | None:
    """A `chrom` cell as stored: a spelling of a primary-assembly contig becomes its member (`chr12` →
    `12`, `chrM` → `MT`); anything else is returned as written, refused or kept by the model's own rule."""
    normalized = normalize_chrom(value)
    if normalized is not None and (member := normalized.upper()) in ASSEMBLY_CONTIGS:
        return member
    return value


#: The type of every `chrom` field: the fold runs on input, so the stored cell is the key.
ChromCell = Annotated[str | None, AfterValidator(fold_chrom)]


def gene_key(gene: str) -> str:
    """A gene symbol as two cells compare it: case and surrounding space do not make two genes (RM351,
    RM356). `Cyp2c19` and `CYP2C19` are one gene to every check, key and selector."""
    return gene.strip().casefold()


def drug_key(drug: str) -> str:
    """A drug name as two cells compare it: `Azathioprine` and `azathioprine` are one drug, one key and
    one `(sex, drug)` scope. A separate function from `gene_key` although the body is the same, because
    the two are different claims about different vocabularies and either may need to move alone."""
    return drug.strip().casefold()


def doi_token(raw: str) -> str | None:
    """The DOI a free-form cell names, as two cells compare it, or `None` when it names none.

    The token is lower-cased (DOIs are case-insensitive) and loses a trailing `.`, `,`, `;` or quote and an
    unbalanced closing bracket, which a DOI pasted from prose carries and a registered DOI does not end in. The `None` arm is for text that is not
    a validated `doi` cell — a registry's answer, a free-text field."""
    match = DOI_PATTERN.search(raw)
    if match is None:
        return None
    token = match.group(0).rstrip(_DOI_TRAILING)
    # A closing bracket or quote the token does not open is the prose around it: `(10.1/x)`. One the token
    # opens is part of the DOI (`10.1016/0140-6736(17)30058-2`), so only an unbalanced one goes.
    while (
        token and token[-1] in _DOI_CLOSERS and token.count(token[-1]) > token.count(_DOI_CLOSERS[token[-1]])
    ):
        token = token[:-1].rstrip(_DOI_TRAILING)
    return token.casefold()


def doi_key(doi: str) -> str:
    """A `doi` cell's key: `doi_token` when it carries one, else the stripped cell lower-cased.

    A validated `doi` cell always carries a token (`validate_doi_cell`), so the fallback is reached only by
    a caller keying text the model did not validate."""
    token = doi_token(doi)
    return token if token is not None else doi.strip().casefold()


#: The comparison of each compared kind, by column name. A column absent here compares verbatim.
#: `chrom` is folded on input, so its key is the fold (a fixed point on a stored cell) and a selector's
#: `chrom=chr12` meets a stored `12`.
COMPARISON_KEYS: dict[str, Callable[[str], str | None]] = {
    "gene": gene_key,
    "modifier_gene": gene_key,
    "drug": drug_key,
    "doi": doi_key,
    "chrom": fold_chrom,
}


def comparison_key[T](column: str, value: T) -> T | str | None:
    """`value` of `column` as any two cells of it are compared: through `COMPARISON_KEYS`, else as is.
    `None` stays `None` — an unstated cell is never equal to a stated one by normalization."""
    if value is None:
        return None
    key = COMPARISON_KEYS.get(column)
    return key(str(value)) if key is not None else value


def distinct_spellings(values: Iterable[str | None], column: str) -> list[str]:
    """The distinct values of `column` by its comparison, each in its first spelling, sorted.

    For a published list (`manifest.stats.genes`): `APOE` and `Apoe` are one gene, named as it was first
    written, and the list is sorted so its order cannot drift."""
    first: dict[str | None, str] = {}
    for value in values:
        if value:
            first.setdefault(comparison_key(column, value), value)
    return sorted(first.values())
