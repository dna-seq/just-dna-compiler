"""Check the published mirrored-site findings on every fixture the compiler suite compiles."""

import re
from collections import Counter
from collections.abc import Sequence

import pytest
from just_dna_compiler.compiler import manifest
from just_dna_format.findings import CodedWarning, classify


@pytest.fixture(autouse=True)
def _one_mirrored_finding_per_site(monkeypatch: pytest.MonkeyPatch) -> None:
    def checked_classify(warnings: Sequence[str]) -> tuple[list[str], dict[str, int]]:
        carried, summary = classify(warnings)
        code = "rsid_genotype_reads_as_two_events"
        named = []
        for warning in warnings:
            if isinstance(warning, CodedWarning) and warning.code == code:
                rsid, _, reading = warning.partition(": ")
                # A claimed coordinate key and the mirror's chrom:start name the same site.
                sites = set(re.findall(r"\b([\w.-]+:\d+)\b", reading))
                assert len(sites) == 1, warning
                named.append((rsid, sites.pop()))
        assert Counter(named) == Counter(set(named)), named
        assert summary.get(code, 0) == len(set(named))
        return carried, summary

    # At publication the warning still carries its code. The manifest model keeps its text.
    monkeypatch.setattr(manifest, "classify", checked_classify)
