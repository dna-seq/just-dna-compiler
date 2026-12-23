"""Compare the compiled rules with the trial's direct reading of Figure 2 and the skin text."""

import shutil
from collections.abc import Sequence
from itertools import combinations_with_replacement, product
from pathlib import Path

import polars as pl
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_format.keys import cell_key
from just_dna_format.meta import MetaRow, evaluate_rule, evaluate_rules

_HART = Path(__file__).resolve().parents[2] / "reference_examples" / "hart_2013"
_SITES = (
    "rs12913832",
    "rs16891982",
    "rs6119471",
    "rs12203592",
    "rs12896399",
    "rs1426654",
    "rs1545397",
    "rs885479",
)
_GENOTYPES = [
    tuple("/".join(pair) for pair in combinations_with_replacement(bases, 2))
    for bases in ("AG", "CG", "CG", "CT", "GT", "AG", "AT", "AG")
]


def _tree(calls: Sequence[str]) -> dict[str, set[str]]:
    root, slc45, asip, irf, slc24, slc24a5, oca, mc1r = calls
    eye = set()
    if root == "G/G":
        if slc45 == "C/C":
            eye.add("green")
        if irf == "T/T":
            eye.add("blue")
        if not eye:
            eye.add("blue" if slc24 == "T/T" else "not brown")
    else:
        if asip == "G/G" or slc45 == "C/C":
            eye.add("brown")
        if irf == "T/T":
            eye.add("green")
        if not eye:
            eye.add("brown" if root == "A/A" and slc24 == "G/G" else "not blue")
    light = [root == "G/G", slc45 == "G/G", slc24a5 == "A/A"]
    if all(light):
        skin = "light"
    elif sum([*light, oca == "T/T", mc1r == "A/A"]) >= 2:
        skin = "not dark"
    else:
        skin = "no light-skin rule applies"
    return {
        "hart_eye": eye,
        "hart_skin_light": {skin},
        "hart_skin_dark": {"not light"} if asip == "G/G" else set(),
    }


def test_hart(tmp_path: Path) -> None:
    spec = shutil.copytree(_HART, tmp_path / "spec")
    out = tmp_path / "out"
    first = compile_module(spec, out, strict=True)
    assert first.success and first.manifest, first.errors
    assert first.manifest.meta_selectors == []
    assert "source_row_unused" not in first.manifest.compilation.warnings_summary
    sources = pl.read_parquet(out / "sources.parquet")
    assert "ensembl" in sources.filter(pl.col("layer") == "resolution")["source"]
    rev = reverse_module(out, tmp_path / "rev")
    second = compile_module(rev, tmp_path / "again", strict=True)
    assert second.success and second.manifest, second.errors
    assert first.manifest.content_signature == second.manifest.content_signature
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    for name in ("meta", "meta_resolved"):
        assert pl.read_parquet(out / f"{name}.parquet").is_empty()
    rules = pl.read_parquet(out / "meta_rules.parquet").to_dicts()
    groups: dict[str, list[int]] = {}
    for index, rule in enumerate(rules):
        key = cell_key(MetaRow, "rule_set", rule["rule_set"])
        assert isinstance(key, str)
        groups.setdefault(key, []).append(index)
    assert set(groups) == set(_tree([g[0] for g in _GENOTYPES]))
    assert {m["key"][0] for r in rules for m in r["matches"]} == set(_SITES)
    for handle, indices in groups.items():
        relevant = {m["key"][0] for i in indices for m in rules[i]["matches"]}

        def answer(
            calls: tuple[str | None, ...], *, rule_set: str = handle
        ) -> tuple[set[str] | None, set[str]]:
            rows = [rules[i] for i in groups[rule_set]]
            fallback = next((r["otherwise"] for r in rows if r["otherwise"]), None)
            sample = dict(zip(_SITES, calls, strict=True))
            evidence = []
            for rule in rows:
                members = []
                for match in rule["matches"]:
                    site, genotype = match["key"]
                    value = sample[site]
                    members.append({site: None if value is None else value == genotype})
                evidence.append(
                    (
                        rule["rule_rank"],
                        rule["phenotype"],
                        evaluate_rule(members, min_count=rule["min_count"]),
                    )
                )
            return evaluate_rules(evidence, otherwise=fallback)

        # Keep each conflict and each independent skin answer, including the cases
        # where only the second skin set classifies. Compare the actual genotypes
        # in each class so two mistakes cannot cancel out in a count.
        expected: dict[frozenset[str] | None, set[tuple[str | None, ...]]] = {}
        observed: dict[frozenset[str] | None, set[tuple[str | None, ...]]] = {}
        for complete in product(*_GENOTYPES):
            labels, missing = answer(complete)
            assert not missing and labels is not None
            expected.setdefault(frozenset(_tree(complete)[handle]), set()).add(complete)
            observed.setdefault(frozenset(labels), set()).add(complete)
        # Project every partial genotype onto the sites this set actually reads.
        for partial in product(
            *[(*g, None) if site in relevant else (g[0],) for site, g in zip(_SITES, _GENOTYPES, strict=True)]
        ):
            if None not in partial:
                continue
            result, missing = answer(partial)
            absent = {site for site, gt in zip(_SITES, partial, strict=True) if gt is None}
            possibilities = {
                frozenset(_tree(filled)[handle])
                for filled in product(
                    *[g if gt is None else (gt,) for g, gt in zip(_GENOTYPES, partial, strict=True)]
                )
            }
            settled = possibilities.pop() if len(possibilities) == 1 else None
            expected.setdefault(settled, set()).add(partial)
            observed.setdefault(None if result is None else frozenset(result), set()).add(partial)
            if result is None:
                assert missing and missing <= absent
            else:
                assert not missing
        assert observed == expected, handle
