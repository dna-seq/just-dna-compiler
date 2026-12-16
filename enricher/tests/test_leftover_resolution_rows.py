"""RM569 (S212): what `enrich` does with a recorded `resolution.csv` row for a variant no table names.

The assembly loop walks the module's subjects, so such a row was left out of the next table, a hand
placement (`source=manual`) included, and nothing said so. A machine row can be placed again; a person's
cannot. Now the `manual` row stays, every other one goes, and the run names both. Everything here is
offline or reads from a stand-in, and every expected value is read off the module at runtime.
"""

import csv
import json
import logging
import shutil
from pathlib import Path

import httpx
import pytest
from just_dna_compiler.compiler import validate_spec
from just_dna_enricher.enrich import EnrichmentError, enrich
from just_dna_enricher.grch37 import Grch37Client
from just_dna_enricher.net import PacingGate
from just_dna_enricher.sequences import SequenceProxy
from just_dna_format.vrs import refget_accession

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_PHRASE = "no table in this module names"
_KEPT = "Kept in resolution.csv:"
_DROPPED = "Left out of resolution.csv:"

#: The reporter's two rows (S212): a machine negative, and lactase persistence placed by hand.
_MACHINE = {"variant_key": "rs479744", "rsid": "rs479744", "source": "ensembl", "status": "not_found"}
_HAND = {
    "variant_key": "rs4988235",
    "rsid": "rs4988235",
    "chrom": "2",
    "start": "135851076",
    "ref": "G",
    "alts": "A",
    "source": "manual",
    "status": "resolved",
}


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _header(path: Path) -> list[str]:
    with path.open(newline="", encoding="utf-8") as handle:
        return next(csv.reader(handle))


def _rewrite(path: Path, header: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=header, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _add(spec: Path, *rows: dict[str, str]) -> list[dict[str, str]]:
    """Add rows to the module's table, in its own sort order, and return them as the file holds them."""
    path = spec / "resolution.csv"
    header = _header(path)
    blank = dict.fromkeys(header, "") | {"genome_build": "GRCh38", "locus_index": "0"}
    added = [{name: (blank | row)[name] for name in header} for row in rows]
    merged = sorted([*_read(path), *added], key=lambda r: (r["variant_key"], int(r["locus_index"])))
    _rewrite(path, header, merged)
    return added


def _hfe(tmp_path: Path, name: str = "hfe") -> Path:
    spec = tmp_path / name
    shutil.copytree(_EXAMPLES / "hfe_hemochromatosis", spec)
    return spec


def _rows_of(spec: Path, key: str) -> list[dict[str, str]]:
    return [row for row in _read(spec / "resolution.csv") if row["variant_key"] == key]


def _said(caplog: pytest.LogCaptureFixture) -> list[str]:
    """The run's lines about leftover rows, and none other."""
    return [m for m in caplog.messages if m.startswith((_KEPT, _DROPPED))]


def _same_cells(before: dict[str, str], after: dict[str, str]) -> bool:
    """Every cell as recorded; a column the writer added or omitted holds nothing."""
    return all((before.get(name) or "") == (after.get(name) or "") for name in {*before, *after})


# ── the report, as S212 made it ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("rederive", [False, True])
def test_the_hand_row_stays_the_machine_row_goes_and_both_are_named(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, rederive: bool
) -> None:
    spec = _hfe(tmp_path)
    own = {row["variant_key"] for row in _read(spec / "resolution.csv")}
    _machine, hand = _add(spec, _MACHINE, _HAND)

    with caplog.at_level(logging.WARNING):
        enrich(spec, offline=True, rederive=rederive)
    (kept,) = _rows_of(spec, _HAND["variant_key"])
    assert _same_cells(hand, kept)
    assert {row["variant_key"] for row in _read(spec / "resolution.csv")} == own | {_HAND["variant_key"]}
    dropped_line, kept_line = _said(caplog)
    assert dropped_line.startswith("Left out of resolution.csv:") and _PHRASE in dropped_line
    assert _MACHINE["variant_key"] in dropped_line and _HAND["variant_key"] not in dropped_line
    assert kept_line.startswith("Kept in resolution.csv:") and _PHRASE in kept_line
    assert _HAND["variant_key"] in kept_line and _MACHINE["variant_key"] not in kept_line

    # The next lap: nothing left to drop, so the file's bytes stand and the kept line is word for word.
    after_one = (spec / "resolution.csv").read_bytes()
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        enrich(spec, offline=True, rederive=rederive)
    assert (spec / "resolution.csv").read_bytes() == after_one
    assert _said(caplog) == [kept_line]


def test_the_validator_names_the_kept_variant_and_no_other(tmp_path: Path) -> None:
    """The two surfaces read one rule: what the run kept is what `derived_row_orphan` goes on naming."""
    spec = _hfe(tmp_path)
    _add(spec, _MACHINE, _HAND)

    def orphans() -> list[str]:
        return [w for w in validate_spec(spec).warnings if w.startswith("resolution.csv") and _PHRASE in w]

    (before,) = orphans()
    assert f"{sorted([_MACHINE['variant_key'], _HAND['variant_key']])}" in before
    enrich(spec, offline=True)
    (after,) = orphans()
    assert f"{[_HAND['variant_key']]}" in after


# ── a scoped re-derivation carries the row byte for byte ─────────────────────────────────────────

_YAML = (
    "schema_version: '1.0'\nmodule:\n  name: demo\n  title: Demo\n  description: d\n  report_title: Demo\n"
)
_VARIANTS = "rsid,genotype,state,conclusion\nrs1801133,A/G,risk,c\nrs429358,C/T,risk,c\nrs7412,C/T,risk,c\n"
_ANSWERS: dict[str, list[dict[str, object]]] = {
    "rs1801133": [{"chrom": "1", "start": 11796321, "ref": "G", "alts": "A"}],
    "rs429358": [{"chrom": "19", "start": 44908684, "ref": "T", "alts": "C"}],
    "rs7412": [{"chrom": "19", "start": 44908822, "ref": "C", "alts": "T"}],
}


class _Resolver:
    """Live Ensembl, answering from `_ANSWERS` and from what a test adds to it."""

    def __init__(self, extra: dict[str, list[dict[str, object]]] | None = None) -> None:
        self.answers = _ANSWERS | (extra or {})

    def resolve_rsid(self, rsid: str) -> tuple[list[dict[str, object]] | None, str | None]:
        return self.answers.get(rsid, []), "ensembl-rest"

    def close(self) -> None:
        return None


def _demo(tmp_path: Path, name: str = "demo") -> Path:
    spec = tmp_path / name
    spec.mkdir(parents=True)
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    (spec / "variants.csv").write_text(_VARIANTS, encoding="utf-8")
    _online(spec)
    return spec


def _online(spec: Path, **kwargs: object):
    options: dict[str, object] = {
        "ensembl_cache": spec.parent / "no-ensembl",
        "clinvar_cache": spec.parent / "no-clinvar",
        "resolver": _Resolver(),
        "download": False,
        "use_gnomad": False,
        "mint_vrs": False,
        "verify_ref": False,
        "verify_clinsig": False,
        "verify_rsids": False,
        "verify_datasets": False,
    }
    return enrich(spec, **(options | kwargs))


def _record_of(path: Path, key: str) -> list[bytes]:
    return [line for line in path.read_bytes().splitlines(keepends=True) if line.startswith(key.encode())]


def test_a_scoped_rederivation_keeps_the_hand_rows_own_bytes(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _demo(tmp_path)
    _add(spec, _MACHINE, _HAND)
    path = spec / "resolution.csv"
    # A spelling the writer would not choose, so the byte comparison can tell a copy from a rewrite.
    (plain,) = _record_of(path, _HAND["variant_key"])
    quoted = plain.replace(b"rs4988235,rs4988235", b'rs4988235,"rs4988235"', 1)
    path.write_bytes(path.read_bytes().replace(plain, quoted))

    with caplog.at_level(logging.WARNING):
        _online(spec, rederive_subjects=["rs7412"])
    assert _record_of(path, _HAND["variant_key"]) == [quoted]
    assert _rows_of(spec, _MACHINE["variant_key"]) == []
    assert [line.split(":")[0] for line in _said(caplog)] == [_DROPPED[:-1], _KEPT[:-1]]


def test_a_scoped_lap_with_nothing_to_drop_leaves_the_whole_file_alone(tmp_path: Path) -> None:
    spec = _demo(tmp_path)
    _add(spec, _HAND)
    before = (spec / "resolution.csv").read_bytes()
    _online(spec, rederive_subjects=["rs7412"])
    _online(spec, rederive_subjects=["rs7412"])
    assert _record_of(spec / "resolution.csv", "rs4988235") == [
        line for line in before.splitlines(keepends=True) if line.startswith(b"rs4988235")
    ]


# ── the kept row reaches the table and nothing else ──────────────────────────────────────────────


def _without_times(node: object) -> object:
    if isinstance(node, dict):
        return {k: _without_times(v) for k, v in node.items() if k not in _TIMES}
    if isinstance(node, list):
        return [_without_times(item) for item in node]
    return node


_TIMES = frozenset({"checked_at", "fetched_at", "produced_at"})


def _others(spec: Path) -> dict[str, object]:
    """Every file of the module but the hand row's own record, read so that two runs can be compared."""
    out: dict[str, object] = {}
    for path in sorted(p for p in spec.rglob("*") if p.is_file()):
        name = str(path.relative_to(spec))
        if path.suffix == ".json":
            out[name] = _without_times(json.loads(path.read_text(encoding="utf-8")))
        elif path.suffix == ".csv":
            out[name] = [
                _without_times(row) for row in _read(path) if row.get("variant_key") != _HAND["variant_key"]
            ]
        else:
            out[name] = path.read_bytes()
    return out


@pytest.mark.parametrize("rederive", [False, True])
def test_the_kept_row_changes_nothing_else_the_run_writes_or_returns(tmp_path: Path, rederive: bool) -> None:
    """With a licensed `authority` on it, so a licence row read off the kept row would show."""
    with_row, without = _demo(tmp_path / "a"), _demo(tmp_path / "b")
    _add(with_row, _HAND | {"authority": "gnomad"})
    options = {"rederive": rederive, "verify_ref": True, "sequences": _Reference(), "mint_vrs": True}
    one, other = _online(with_row, **options), _online(without, **options)
    assert _rows_of(with_row, _HAND["variant_key"]), "the row under test must be there"
    assert [r.model_dump(exclude={"fetched_at"}) for r in one.rows] == [
        r.model_dump(exclude={"fetched_at"}) for r in other.rows
    ]
    assert (one.unresolved, one.ref_mismatches) == (other.unresolved, other.ref_mismatches)
    assert _others(with_row) == _others(without)


class _Reference(SequenceProxy):
    """GRCh38 at the demo module's own loci, plus the true base at the hand row's (`N` elsewhere)."""

    def __init__(self) -> None:
        super().__init__()
        loci = [locus for group in _ANSWERS.values() for locus in group]
        self.bases = {
            (refget_accession(str(locus["chrom"]), "GRCh38"), int(str(locus["start"])) - 1): str(locus["ref"])
            for locus in loci
        }
        self.bases[(refget_accession("2", "GRCh38"), int(_HAND["start"]) - 1)] = _HAND["ref"]

    def proxy(self) -> object:
        return self

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        return "".join(self.bases.get((accession, at), "N") for at in range(start, end))


def _grch37_agreeing() -> Grch37Client:
    """The wrong-build diagnosis reads GRCh37 for a mismatched row; here it reads the same base."""
    client = Grch37Client(gate=PacingGate(interval=0.0, sleeper=lambda _seconds: None))
    transport = httpx.MockTransport(lambda _request: httpx.Response(200, text=_HAND["ref"]))
    client._client = httpx.Client(transport=transport)
    return client


def test_strict_never_refuses_over_a_row_about_a_variant_the_module_does_not_hold(tmp_path: Path) -> None:
    """The row's `ref` contradicts the reference. The second half is what shows the check is reached."""
    spec = _demo(tmp_path)
    _add(spec, _HAND | {"ref": "C"})
    options = {
        "mode": "strict",
        "verify_ref": True,
        "sequences": _Reference(),
        "grch37_client": _grch37_agreeing(),
    }
    result = _online(spec, **options)
    assert result.ref_mismatches == []
    assert _rows_of(spec, _HAND["variant_key"])

    with (spec / "variants.csv").open("a", encoding="utf-8") as handle:
        handle.write(f"{_HAND['variant_key']},A/C,risk,c\n")
    with pytest.raises(EnrichmentError, match="disagree with the GRCh38 reference"):
        _online(spec, **options)


# ── a run that writes nothing says nothing ───────────────────────────────────────────────────────


def test_a_refused_strict_run_moves_no_row_and_says_neither_line(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _demo(tmp_path)
    _add(spec, _MACHINE, _HAND)
    with (spec / "variants.csv").open("a", encoding="utf-8") as handle:
        handle.write("rs1799945,C/G,risk,c\n")
    before = (spec / "resolution.csv").read_bytes()
    with caplog.at_level(logging.WARNING), pytest.raises(EnrichmentError, match="unresolved after the chain"):
        _online(spec, mode="strict")
    assert (spec / "resolution.csv").read_bytes() == before
    assert _said(caplog) == []


def test_a_run_that_writes_no_table_says_neither_line(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _hfe(tmp_path)
    _add(spec, _MACHINE, _HAND)
    before = (spec / "resolution.csv").read_bytes()
    with caplog.at_level(logging.WARNING):
        enrich(spec, offline=True, write=False)
    assert (spec / "resolution.csv").read_bytes() == before
    assert _said(caplog) == []


# ── the shapes a hand row comes in ───────────────────────────────────────────────────────────────


def test_an_older_header_still_enriches(tmp_path: Path) -> None:
    """The kept row is written through the model, so it never freezes a header a fresh row outgrows."""
    spec = _demo(tmp_path)
    _add(spec, _HAND)
    path = spec / "resolution.csv"
    old = ["variant_key", "rsid", "chrom", "start", "ref", "alts", "genome_build", "locus_index"]
    old += ["source", "status"]
    _rewrite(path, old, _read(path))
    with (spec / "variants.csv").open("a", encoding="utf-8") as handle:
        handle.write("rs1799945,C/G,risk,c\n")
    fresh = {"rs1799945": [{"chrom": "6", "start": 26090951, "ref": "C", "alts": "G"}]}
    _online(spec, resolver=_Resolver(fresh))
    (kept,) = _rows_of(spec, _HAND["variant_key"])
    assert _same_cells(_HAND | {"genome_build": "GRCh38", "locus_index": "0"}, kept)
    (placed,) = _rows_of(spec, "rs1799945")
    assert placed["authority"] == "ensembl", "the fresh row's newer columns must survive the old header"


def test_every_locus_of_a_hand_placed_variant_is_kept(tmp_path: Path) -> None:
    spec = _hfe(tmp_path)
    second = _HAND | {"locus_index": "1", "start": str(int(_HAND["start"]) + 500)}
    added = _add(spec, _HAND, second)
    enrich(spec, offline=True)
    kept = _rows_of(spec, _HAND["variant_key"])
    assert len(kept) == len(added) and all(map(_same_cells, added, kept))


def test_a_machine_locus_beside_a_hand_one_is_dropped_alone(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Judged row by row: the key holds both, the person's row stays and the module still validates."""
    spec = _hfe(tmp_path)
    machine = _HAND | {"source": "ensembl", "start": str(int(_HAND["start"]) + 500)}
    _machine, hand = _add(spec, machine, _HAND | {"locus_index": "1"})
    with caplog.at_level(logging.WARNING):
        enrich(spec, offline=True)
    (kept,) = _rows_of(spec, _HAND["variant_key"])
    assert _same_cells(hand, kept)
    assert len(_said(caplog)) == 2
    assert validate_spec(spec).errors == []


@pytest.mark.parametrize("source", ["manual", "cache"])
def test_a_row_under_a_key_the_module_left_is_named_with_the_present_key(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, source: str
) -> None:
    """The variant is the module's, by its rsID, so the run writes that subject's own row: one placement.
    Neither line may say no table names it, whoever placed it; a person's row is said to be one."""
    spec = _demo(tmp_path)
    (own,) = _ANSWERS["rs7412"]
    old_key = f"{own['chrom']}:{own['start']}:{own['ref']}"
    ids = {"variant_key": old_key, "rsid": "rs7412", "source": source}
    _add(spec, _HAND | {k: str(v) for k, v in own.items()} | ids)
    with caplog.at_level(logging.WARNING):
        _online(spec)
    assert _rows_of(spec, old_key) == [] and len(_rows_of(spec, "rs7412")) == 1
    (line,) = _said(caplog)
    assert line.startswith(_DROPPED) and _PHRASE not in line
    assert ("`source=manual`" in line) is (source == "manual")
    assert f"{old_key} ({own['chrom']}:{own['start']} {own['ref']}>{own['alts']}), now keyed rs7412" in line


def test_a_study_proxys_placement_is_the_modules_own(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """`collect_subjects` asks for an LD proxy (RM331), so its row is a subject's; blank it and it is not."""
    spec = tmp_path / "longevity"
    shutil.copytree(_EXAMPLES / "longevity_studies", spec)
    studies = _read(spec / "studies.csv")
    proxies = {row["proxy_rsid"] for row in studies if row.get("proxy_rsid")}
    assert proxies, "the corpus lost its only study proxy; this test needs another"
    with caplog.at_level(logging.WARNING):
        enrich(spec, offline=True)
    assert _said(caplog) == []
    assert all(_rows_of(spec, proxy) for proxy in proxies)

    named = {row["variant_key"] for row in _read(spec / "resolution.csv")} - proxies
    header = _header(spec / "studies.csv")
    _rewrite(spec / "studies.csv", header, [row | {"proxy_rsid": ""} for row in studies])
    with caplog.at_level(logging.WARNING):
        enrich(spec, offline=True)
    (line,) = _said(caplog)
    assert line.startswith(_DROPPED) and all(proxy in line for proxy in proxies - named)
