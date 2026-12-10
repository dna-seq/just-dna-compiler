"""Versioned GRCh38 RefSeq accessions shared by the enricher’s sequence readers and builders."""

from just_dna_format.vrs import REFSEQ_GRCh38 as GRCH38_ACCESSIONS

#: Nuclear accessions distinguish GRCh38 from GRCh37 in the CIViC build.
GRCH38_REFSEQ_ACCESSIONS: dict[str, str] = {
    accession: chrom for accession, chrom in GRCH38_ACCESSIONS.items() if chrom != "MT"
}
