"""A scoring term asks for its locus like a haplotype does (RM542 B): `collect_subjects` admits each locus
term, keyed as the term stamps it and constrained by the allele it counts, and never a constant."""

import csv
from pathlib import Path

from just_dna_enricher.enrich.subjects import collect_subjects
from just_dna_format.scoring import ModelTermRow

ROWS = [
    {"model": "irisplex", "covariate": "constant", "coefficient": "-0.25"},
    {"model": "irisplex", "rsid": "rs12913832", "effect_allele": "A", "coefficient": "0.5"},
    {"model": "irisplex", "chrom": "15", "start": "28120472", "effect_allele": "G", "coefficient": "0.1"},
]


def test_locus_terms_are_subjects_and_constants_are_not(tmp_path: Path) -> None:
    with (tmp_path / "model_terms.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in ROWS for k in row)))
        writer.writeheader()
        writer.writerows(ROWS)
    subjects = collect_subjects(tmp_path, [])
    expected = [ModelTermRow.model_validate({k: v for k, v in row.items() if v}) for row in ROWS[1:]]
    assert [(s.variant_key, s.rsid, s.chrom, s.start, s.constraint, s.origin) for s in subjects] == [
        (t.variant_key, t.rsid, t.chrom, t.start, t.effect_allele, "model_terms.csv") for t in expected
    ]
    assert all(s.variant_key for s in subjects)
