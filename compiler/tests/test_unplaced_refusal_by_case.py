"""RM584: the strict aggregate tells the author what the compiler knows about each unplaced row."""

import ast
import csv
import inspect
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, resolution_step, reverse_module, validate_spec

from compiler.tests import test_a_mirrored_indel_genotype_names_one_event as mirrors
from compiler.tests.test_resolution_table import _cache, _spec

_HEADER = "rsid,genotype,state,conclusion\n"
_VARIANT = "rs1801133,A/G,neutral,t\n"
_TABLE = "variant_key,rsid,genome_build,source,status,dbsnp_history_release\n"
_MISS = "rs1801133,rs1801133,GRCh38,cache,not_found,\n"
_LOCUS = "variant_key,rsid,chrom,start,ref,alts,locus_index\n"
_CLOSE = "Compiling without strict publishes these rows unplaced. That is an author's choice, not a fix."
_NO_ROW = "no row for the key in resolution.csv"
_BUILD = "the resolution table is not read for this build"
_FILE = "no resolution.csv"
_FLAG = "drop --no-resolve"


def _aggregate(errors: list[str]) -> str:
    [sentence] = [e for e in errors if "unresolved genomic positions" in e]
    return sentence


def _parity(spec: Path, *, resolve: bool = True) -> str:
    validation = validate_spec(spec, strict=True, resolve_with_ensembl=resolve)
    compile_result = compile_module(spec, spec.parent / "out", strict=True, resolve_with_ensembl=resolve)
    assert not validation.valid and not compile_result.success
    sentence = _aggregate(validation.errors)
    assert sentence == _aggregate(compile_result.errors)
    return sentence


def _check(sentence: str) -> None:
    assert "ensembl_cache=" not in sentence
    assert "compile without strict." not in sentence
    assert sentence.endswith(_CLOSE)
    assert sentence.count(_CLOSE) == 1


@pytest.mark.parametrize(
    ("resolve", "build", "table", "expected"),
    [
        (True, "GRCh38", None, [_FILE]),
        (False, "GRCh38", _TABLE + _MISS, [_FLAG]),
        (True, "GRCh37", _TABLE + _MISS, [_BUILD]),
        (False, "GRCh37", None, [_FLAG, _BUILD, _FILE]),
    ],
)
def test_every_reason_in_order(
    tmp_path: Path, resolve: bool, build: str, table: str | None, expected: list[str]
) -> None:
    spec = _spec(tmp_path / "spec", _HEADER + _VARIANT, table)
    with (spec / "module_spec.yaml").open("a") as stream:
        stream.write(f"genome_build: {build}\n")
    sentence = _parity(spec, resolve=resolve)
    assert {word for word in (_FLAG, _BUILD, _FILE) if word in sentence} == set(expected)
    assert sorted(expected, key=sentence.index) == expected
    assert ("run just-dna-enricher enrich" in sentence) == (_FILE in expected)
    # Since RM683 enrich does place an animal's rsIDs, so the remedy names the compiler, never enrich, as the
    # one that reads no table off GRCh38.
    assert ("author coordinates" in sentence and "the compiler reads none outside GRCh38" in sentence) == (
        _BUILD in expected
    )
    assert "enrich cannot" not in sentence
    assert "snapshot read" not in sentence
    _check(sentence)


@pytest.mark.parametrize("table", [_TABLE, _TABLE + "rs429358,rs429358,GRCh38,cache,not_found,\n"])
def test_no_row_does_not_guess_which_of_four_causes(tmp_path: Path, table: str) -> None:
    spec = _spec(tmp_path / "spec", _HEADER + _VARIANT, table)
    sentence = _parity(spec)
    assert sentence.startswith(
        "strict compile: 1 variant(s) have unresolved genomic positions after resolution: "
        "rs1801133. A partial artifact would not be byte-reproducible;"
    )
    assert _NO_ROW in sentence and _FILE not in sentence
    for phrase in (
        "enrich did not place",
        "report",
        "rejected every answer on the authored alleles",
        "placements that disagree",
        "a link it could not reach",
        "authored after the run",
        "just-dna-enricher enrich --strict",
        "refuses with the reason",
    ):
        assert phrase in sentence
    _check(sentence)


def test_no_row_survives_reverse(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", _HEADER + _VARIANT, _TABLE)
    artifact = tmp_path / "artifact"
    result = compile_module(spec, artifact, strict=False)
    assert result.success, result.errors
    restored = reverse_module(artifact, tmp_path / "restored")
    with next(restored.rglob("resolution.csv")).open() as stream:
        assert "rs1801133" not in {r["variant_key"] for r in csv.DictReader(stream)}
    first = _parity(spec)
    assert first == _parity(restored)
    assert _NO_ROW in first
    _check(first)


@pytest.mark.parametrize(
    ("table", "phrase"),
    [
        (
            _TABLE + _MISS,
            "1 rsID(s) are absent from the snapshot read: rs1801133. dbSNP may have merged or retired them. Re-derive with the dbSNP history snapshot.",
        ),
        (
            _TABLE + _MISS.rstrip() + "dbsnp-157\n",
            "For 1 rsID(s), dbSNP history was read and supplied no placement: rs1801133.",
        ),
        (_TABLE + _MISS.replace("cache", "manual"), "resolution.csv records not_found"),
        (_TABLE + _MISS.replace("GRCh38", "GRCh37"), "only on another build"),
        (_LOCUS + "rs1801133,rs1801133,,,,,0\n", "incomplete coordinate"),
        (_LOCUS + "rs1801133,rs1801133,1,,G,A,0\n", "incomplete coordinate"),
    ],
)
def test_table_without_a_position(tmp_path: Path, table: str, phrase: str) -> None:
    sentence = _parity(_spec(tmp_path / "spec", _HEADER + _VARIANT, table))
    assert phrase in sentence
    assert _NO_ROW not in sentence
    _check(sentence)


def test_groups_have_their_own_totals_and_bounded_examples(tmp_path: Path) -> None:
    missing = ["rs429358", "rs2802292", "rs10455872", "rs7412"]
    variants = _HEADER + _VARIANT + "".join(f"{rsid},A/G,neutral,t\n" for rsid in missing)
    sentence = _parity(_spec(tmp_path / "spec", variants, _TABLE + _MISS))
    assert f"{len(missing) + 1} variant(s) have unresolved" in sentence
    examples = ", ".join(sorted(missing)[:3])
    assert f"{len(missing)} variant(s) ({examples} … and {len(missing) - 3} more): {_NO_ROW}" in sentence
    assert "1 rsID(s) are absent from the snapshot read: rs1801133." in sentence
    _check(sentence)


def test_rejected_loci_precede_the_pointer_in_both_public_results(tmp_path: Path) -> None:
    loci = ["5,500,A,T,0", "6,600,A,T,1"]
    table = _LOCUS + "".join(f"rs999,rs999,{locus}\n" for locus in loci)
    spec = _spec(tmp_path / "spec", _HEADER + "rs999,C/G,neutral,t\n", table)
    compiled = compile_module(spec, tmp_path / "out", strict=True)
    validated = validate_spec(spec, strict=True)
    assert compiled.errors == validated.errors
    sentence = _aggregate(compiled.errors)
    refusals = [e for e in compiled.errors if "cannot host the authored genotype" in e]
    assert {e.split("locus ")[1].split()[0] for e in refusals} == {
        ":".join(row.split(",")[:2]) for row in loci
    }
    assert all(compiled.errors.index(e) < compiled.errors.index(sentence) for e in refusals)
    assert "see the refusal above" in sentence and "fix the genotype" not in sentence
    _check(sentence)


def test_every_mirrored_spelling_already_claimed(tmp_path: Path) -> None:
    rows = mirrors._HEADER + mirrors._RSID_ROW + ",11,108256251,CT,C,C/CT,risk,del,ATM\n"
    rows += ",11,108256251,C,CT,C/CT,risk,ins,ATM\n"
    spec = mirrors._spec(tmp_path, rows, mirrors._S158_UNASKED_LOCI, "rs1057516393")
    sentence = _parity(spec)
    assert "authored coordinate rows already claim" in sentence
    assert "see the refusal above" not in sentence
    _check(sentence)


def test_deprecated_reference_is_compile_only(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", _HEADER + "rs7412,C/T,neutral,t\n")
    with pytest.warns(DeprecationWarning):
        result = compile_module(spec, tmp_path / "out", strict=True, ensembl_cache=_cache(tmp_path))
    sentence = _aggregate(result.errors)
    assert "the deprecated Ensembl reference supplied no position" in sentence
    assert _FILE in sentence
    _check(sentence)


def test_no_identifier_fails_before_resolution(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", _HEADER + ",C/T,neutral,t\n")
    errors = validate_spec(spec, strict=True).errors
    assert any("At least one identifier" in e for e in errors)
    assert not any("unresolved genomic positions" in e for e in errors)


@pytest.mark.parametrize("reasons", [frozenset(), frozenset({"typo"})])
def test_no_table_needs_known_reasons(reasons: frozenset[str]) -> None:
    with pytest.raises(ValueError):
        resolution_step.unplaced_refusal([], None, no_table_reasons=reasons)


def test_omitting_reasons_requires_a_table() -> None:
    with pytest.raises(ValueError):
        resolution_step.unplaced_refusal([], None)


def test_distinct_words_for_every_arm() -> None:
    words = resolution_step._UNPLACED_WORDS
    # Walk the classifier's returns so a new case cannot silently inherit a catch-all sentence.
    classifier = ast.parse(inspect.getsource(resolution_step._table_arm))
    table_arms: set[str] = set()
    for node in ast.walk(classifier):
        if isinstance(node, ast.Return):
            result = node.value
            for arm in (result.body, result.orelse) if isinstance(result, ast.IfExp) else (result,):
                assert isinstance(arm, ast.Constant) and isinstance(arm.value, str)
                table_arms.add(arm.value)
    assert set(words) == resolution_step._NO_TABLE_REASONS | table_arms | {"snapshot", "history"}
    assert len(set(words.values())) == len(words)
