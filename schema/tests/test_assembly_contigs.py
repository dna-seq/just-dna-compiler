"""RM666: the recorded assembled molecules and their independent live check."""

import json
import urllib.request
from pathlib import Path

import pytest
from just_dna_format import spelling
from just_dna_format.base import field_vocabularies
from just_dna_format.keys import cell_key, key_variant
from just_dna_format.spec import StudyRow, VariantRow


def test_assembly_reports() -> None:
    source = Path(__file__).with_name("assemblies-ncbi-2026-12-24.json")
    expected = {
        item["assembly"]: (item["taxon"], item["accession"], set(item["assembled_molecules"]) | {"MT"})
        for item in json.loads(source.read_bytes())["assemblies"]
    }
    human = {str(i) for i in range(1, 23)} | {"X", "Y", "MT"}
    assert spelling.VALID_CHROMOSOMES == human
    expected.update(dict.fromkeys(("GRCh38", "GRCh37", "T2T-CHM13", "T2T-CHM13v2.0"), (9606, None, human)))
    assert {name: (a.taxon, a.accession, a.contigs) for name, a in spelling.ASSEMBLIES.items()} == expected
    union = set().union(*(row[2] for row in expected.values()))
    assert spelling.ASSEMBLY_CONTIGS == union
    assert set(field_vocabularies(VariantRow)["chrom"]["options"]) == union


@pytest.mark.network
def test_live_assembly_reports() -> None:
    for name, assembly in spelling.ASSEMBLIES.items():
        if assembly.accession is None:
            continue
        url = (
            f"https://api.ncbi.nlm.nih.gov/datasets/v2/genome/accession/{assembly.accession}/sequence_reports"
        )
        with urllib.request.urlopen(
            f"{url}?role_filters=assembled-molecule&page_size=1000", timeout=30
        ) as response:
            data = json.load(response)
        assert not data.get("next_page_token")
        assert {row["chr_name"] for row in data["reports"]} | {"MT"} == assembly.contigs, name


@pytest.mark.parametrize("spelling_of_contig,member", [("chrA1", "A1"), ("a1", "A1"), ("chr30", "30")])
def test_variant_selector_and_stored_contig_agree(spelling_of_contig: str, member: str) -> None:
    assert cell_key(VariantRow, "chrom", spelling_of_contig) == cell_key(VariantRow, "chrom", member)
    assert StudyRow(chrom=spelling_of_contig, start=1, ref="C", pmid="30642433").chrom == member


def test_coordinate_keys_fold_every_assembly_member() -> None:
    for member in sorted(spelling.ASSEMBLY_CONTIGS):
        assert key_variant(f"chr{member.lower()}:12:A") == key_variant(f"{member}:12:A")


def test_species_names_cover_the_assemblies_unambiguously() -> None:
    assert set(spelling.SPECIES_NAMES) == {a.taxon for a in spelling.ASSEMBLIES.values()}
    seen: set[str] = set()
    for names in spelling.SPECIES_NAMES.values():
        assert names and seen.isdisjoint(names)
        seen.update(names)
