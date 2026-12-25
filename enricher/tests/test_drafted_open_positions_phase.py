"""RM266 on RM669's real table: a CPIC draft's open positions reach `compilation.diplotype_ambiguities`.

The compiler's own tests inject open positions by hand; here the drafter writes them from CPIC's IUPAC
letters, offline, and the compiled module is checked end to end: the `open` kind is filled, the
pre-flight and the compile publish the same phase sentences, and `compile → reverse → compile` keeps
the digests and the manifest-only field.
"""

from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler.reverse import reconstructed_projection
from just_dna_compiler.compiler.table_checks import OPEN_POSITIONS_PHRASE
from just_dna_enricher.cpic import CpicSnapshotClient
from just_dna_enricher.locations import resolve_cpic_reference
from just_dna_enricher.pgx_draft import draft_gene
from just_dna_format.manifest import read_manifest

_ROOT = Path(__file__).resolve().parents[2]
#: The committed CPIC slice (RM625), which carries CYP2D6 whole, its IUPAC positions included.
_SLICE = _ROOT / "assets" / "cpic_rm625"
#: Read at import, before the autouse fence blanks the lanes, as `test_cpic_notation` does.
_SNAPSHOT = resolve_cpic_reference()
_needs_snapshot = pytest.mark.skipif(
    _SNAPSHOT is None, reason="no provisioned CPIC snapshot (`just-dna-enricher cache pull cpic`)"
)
_YAML = (
    'schema_version: "1.0"\n'
    "module:\n  name: rm266\n  title: T\n  report_title: T\n  description: d\n"
    "genome_build: GRCh38\n"
)
#: Phrases of the three phase sentences, the open one RM266's own constant.
_PHASE_PHRASES = ("defines identically", "indistinguishable without phase", OPEN_POSITIONS_PHRASE)


def _phase_sentences(warnings: list[str]) -> list[str]:
    return [w for w in warnings if any(phrase in w for phrase in _PHASE_PHRASES)]


@pytest.mark.parametrize(
    ("snapshot", "gene", "alleles"),
    [
        # `*4` carries CYP2D6's twenty open positions; `*1` and `*2` have some of their own.
        pytest.param(_SLICE, "CYP2D6", ("*1", "*2", "*4", "*10", "*41"), id="slice-CYP2D6"),
        pytest.param(_SNAPSHOT, "CYP2C19", (), marks=_needs_snapshot, id="snapshot-CYP2C19"),
    ],
)
def test_a_drafted_gene_publishes_its_open_groups_and_round_trips(
    tmp_path: Path, snapshot: Path | None, gene: str, alleles: tuple[str, ...]
) -> None:
    assert snapshot is not None
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    draft_gene(
        spec,
        gene,
        alleles=alleles,
        declared_use="non_commercial",
        client=CpicSnapshotClient(snapshot),
        offline=True,
    )
    assert (spec / "haplotype_open_positions.csv").is_file()

    checked = validate_spec(spec)
    first = compile_module(spec, tmp_path / "a1")
    assert checked.valid and first.success, first.errors
    assert first.manifest is not None
    field = first.manifest.compilation.diplotype_ambiguities
    assert field is not None
    entry = field[gene.casefold()]
    open_groups = [group for group in entry.groups if group.kind == "open"]
    assert open_groups and entry.open_complete is True
    sentences = _phase_sentences(first.warnings)
    assert _phase_sentences(checked.warnings) == sentences
    (open_sentence,) = [w for w in sentences if OPEN_POSITIONS_PHRASE in w]
    assert open_sentence.startswith(f"{gene}: {len(open_groups)} group(s)")

    reverse_module(tmp_path / "a1", tmp_path / "rev")
    second = compile_module(tmp_path / "rev", tmp_path / "a2")
    assert second.success, second.errors
    one, two = (
        read_manifest(tmp_path / "a1" / "manifest.json"),
        read_manifest(tmp_path / "a2" / "manifest.json"),
    )
    assert one.artifact.digest == two.artifact.digest
    assert one.content_signature == two.content_signature
    assert one.compilation.diplotype_ambiguities == two.compilation.diplotype_ambiguities
    assert reconstructed_projection(one) == reconstructed_projection(two)
