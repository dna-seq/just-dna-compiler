"""RM268: the live REST rung anchors a one-sided indel, or withholds it — never writes `ref='-'`.

The mapping payloads are the shapes `rest.ensembl.org/variation/human/<rsid>` answered on 2026-09-27,
and the anchor bases are GRCh38 reference bases read from Ensembl's sequence endpoint the same day
(`9:133257521` is `T`, `2:201232808..201232814` is `TAGTAAG`, `7:94431047` is `A`). Domain constants,
not counts: the expected anchored rows follow from them by the VCF left-anchor rule.
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest
from just_dna_enricher.answer_store import AnswerStore, answer_run
from just_dna_enricher.ensembl import DEFAULT_REST_ENDPOINT, EnsemblResolver, _loci_from_rest
from just_dna_enricher.lookup import LookupClients, VariantHint, _lookup_live_loci
from just_dna_enricher.sequences import SequenceProxy, _left_align
from just_dna_format.vocab import ALLELE_PATTERN
from just_dna_format.vrs import refget_accession

_GRCH38_BASES = {("9", 133257521): "T", ("2", 201232808): "T", ("7", 94431047): "A"}


def _read_base(chrom: str, pos: int) -> str | None:
    return _GRCH38_BASES.get((chrom, pos))


def _unreadable(_chrom: str, _pos: int) -> str | None:
    return None


def _mapping(chrom: str, start: int, end: int, allele_string: str) -> dict:
    return {
        "assembly_name": "GRCh38",
        "seq_region_name": chrom,
        "start": start,
        "end": end,
        "allele_string": allele_string,
    }


# rs8176719, the ABO O1 insertion S117 turned on: REST `start` is the base AFTER the interbase point.
_INSERTION = _mapping("9", 133257522, 133257521, "-/C")
# rs3834129, a one-sided deletion over [start, end].
_DELETION = _mapping("2", 201232809, 201232814, "AGTAAG/-")
# rs3917, several insertions at one interbase point.
_MULTI_INSERTION = _mapping("7", 94431048, 94431047, "-/G/GCTGTCC/GT")


def test_an_insertion_is_anchored_on_the_base_before_it() -> None:
    loci, withheld, _, _ = _loci_from_rest({"mappings": [_INSERTION]}, _read_base)
    # The VCF spelling ClinVar and dbSNP use for rs8176719.
    assert loci == [{"chrom": "9", "start": 133257521, "ref": "T", "alts": "TC"}]
    assert withheld == 0


def test_a_one_sided_deletion_is_anchored_on_the_base_before_it() -> None:
    loci, withheld, _, _ = _loci_from_rest({"mappings": [_DELETION]}, _read_base)
    assert loci == [{"chrom": "2", "start": 201232808, "ref": "TAGTAAG", "alts": "T"}]
    assert withheld == 0


def test_every_allele_of_a_multi_allelic_insertion_is_anchored() -> None:
    loci, _, _, _ = _loci_from_rest({"mappings": [_MULTI_INSERTION]}, _read_base)
    assert loci == [{"chrom": "7", "start": 94431047, "ref": "A", "alts": "AG,AGCTGTCC,AGT"}]


def test_every_written_allele_is_in_the_allele_grammar() -> None:
    """The defect's signature was a `ref` the authored grammar refuses; no anchored locus carries one."""
    loci, _, _, _ = _loci_from_rest({"mappings": [_INSERTION, _DELETION, _MULTI_INSERTION]}, _read_base)
    alleles = [locus["ref"] for locus in loci] + [a for locus in loci for a in locus["alts"].split(",")]
    assert alleles and all(ALLELE_PATTERN.fullmatch(allele) for allele in alleles)


def test_an_already_anchored_string_passes_through_without_a_base_read() -> None:
    """rs121908745 and rs113993960 answer two-sided strings; nothing to anchor, so nothing is read.

    Each ALT is handed on in its own spelling (RM381): `TCTT/T/TCTTCTT` is one joint frame, a deletion
    and an insertion padded to one ref, which a caller writes as two records."""

    def must_not_read(chrom: str, pos: int) -> str | None:
        raise AssertionError(f"read a base for an anchored allele string at {chrom}:{pos}")

    payload = {
        "mappings": [
            _mapping("7", 117559587, 117559592, "ATCATC/ATC"),
            _mapping("7", 117559591, 117559594, "TCTT/T/TCTTCTT"),
        ]
    }
    loci, withheld, _, _ = _loci_from_rest(payload, must_not_read)
    assert loci == [
        {"chrom": "7", "start": 117559587, "ref": "ATCA", "alts": "A"},
        {"chrom": "7", "start": 117559591, "ref": "T", "alts": "TCTT"},
        {"chrom": "7", "start": 117559591, "ref": "TCTT", "alts": "T"},
    ]
    assert withheld == 0


def test_an_unreadable_anchor_withholds_the_locus_and_counts_it() -> None:
    loci, withheld, _, _ = _loci_from_rest(
        {"mappings": [_INSERTION, _mapping("1", 11856377, 11856377, "G/A")]}, _unreadable
    )
    assert loci == [{"chrom": "1", "start": 11856377, "ref": "G", "alts": "A"}]  # the SNV is untouched
    assert withheld == 1


def _rest_only(payload: dict) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    return httpx.MockTransport(handler)


def test_resolve_rsid_answers_the_anchored_locus() -> None:
    resolver = EnsemblResolver()
    resolver._read_base = _read_base
    resolver._client = httpx.Client(transport=_rest_only({"mappings": [_INSERTION]}))
    assert resolver.resolve_rsid("rs8176719") == (
        [{"chrom": "9", "start": 133257521, "ref": "T", "alts": "TC"}],
        "ensembl-rest",
    )


def test_shared_resolver_retries_an_anchor_through_its_sequence_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chrom, pos = _INSERTION["seq_region_name"], _INSERTION["end"]
    proxy = Mock(spec=SequenceProxy)
    proxy.subsequence.return_value = None
    monkeypatch.setattr("just_dna_enricher.ensembl.SequenceProxy", Mock(side_effect=AssertionError))
    resolver = EnsemblResolver(sequences=proxy)
    resolver._client = httpx.Client(transport=_rest_only({"mappings": [_INSERTION]}))

    assert resolver.resolve_rsid("rs8176719") == (None, "ensembl-rest")
    proxy.subsequence.return_value = _read_base(chrom, pos)
    loci, *_ = _loci_from_rest({"mappings": [_INSERTION]}, _read_base)
    assert resolver.resolve_rsid("rs8176719") == (loci, "ensembl-rest")
    interval = (refget_accession(chrom), pos - 1, pos)
    assert {call.args for call in proxy.subsequence.call_args_list} == {interval}


def test_ensembl_withholds_an_anchor_after_the_fasta_is_unlinked(
    fasta: Path, caplog: pytest.LogCaptureFixture
) -> None:
    sequences = SequenceProxy(uri="fasta+" + fasta.as_uri())
    assert sequences.proxy() is not None
    fasta.unlink()
    resolver = EnsemblResolver(sequences=sequences)
    with httpx.Client(transport=_rest_only({"mappings": [_INSERTION]})) as client:
        resolver._client = client
        assert resolver.resolve_rsid("rs8176719") == (None, "ensembl-rest")
    assert any(str(fasta) in message and "FileNotFoundError" in message for message in caplog.messages)


_INDELS = {"rs8176719": _INSERTION, "rs3834129": _DELETION, "rs3917": _MULTI_INSERTION}


def _store_resolver(sequences: SequenceProxy | None, *, replay: bool) -> EnsemblResolver:
    def rest(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/info/data":
            return httpx.Response(200, json={"releases": [116]})
        assert not replay, f"replay requested a variation from {request.url}"
        if request.method == "POST":
            ids = json.loads(request.content)["ids"]
            return httpx.Response(200, json={rsid: {"mappings": [_INDELS[rsid]]} for rsid in ids})
        rsid = request.url.path.rsplit("/", 1)[-1]
        return httpx.Response(200, json={"mappings": [_INDELS[rsid]]})

    return EnsemblResolver(sequences=sequences, _client=httpx.Client(transport=httpx.MockTransport(rest)))


def _reference() -> Mock:
    intervals = {
        (refget_accession(chrom), pos - 1, pos): base for (chrom, pos), base in _GRCH38_BASES.items()
    }
    proxy = Mock(spec=SequenceProxy)
    proxy.subsequence.side_effect = lambda accession, start, end: intervals[accession, start, end]
    return proxy


@pytest.mark.parametrize("batch_live", [False, True], ids=["get-then-batch", "batch-then-get"])
def test_store_replays_the_anchored_answer_without_a_sequence_read(
    tmp_path: Path, batch_live: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "answers.sqlite3"
    reference = _reference()
    with answer_run(path), closing(_store_resolver(reference, replay=False)) as resolver:
        live = (
            dict(resolver.resolve_rsids_batched(list(_INDELS)))
            if batch_live
            else {rsid: resolver.resolve_rsid(rsid) for rsid in _INDELS}
        )
    assert live == {
        rsid: (_loci_from_rest({"mappings": [mapping]}, _read_base)[0], "ensembl-rest")
        for rsid, mapping in _INDELS.items()
    }
    assert {call.args for call in reference.subsequence.call_args_list} == {
        (refget_accession(chrom), pos - 1, pos) for chrom, pos in _GRCH38_BASES
    }
    raw = {f"/variation/human/{rsid}": {"mappings": [mapping]} for rsid, mapping in _INDELS.items()}
    assert AnswerStore(path).read(DEFAULT_REST_ENDPOINT, "ensembl_116", list(raw)) == raw
    # A host replaying the completed mapping need not even construct the default proxy.
    monkeypatch.setattr(
        "just_dna_enricher.ensembl.SequenceProxy", Mock(side_effect=AssertionError("sequence setup"))
    )
    with answer_run(path) as run, closing(_store_resolver(None, replay=True)) as resolver:
        replay = (
            {rsid: resolver.resolve_rsid(rsid) for rsid in _INDELS}
            if batch_live
            else dict(resolver.resolve_rsids_batched(list(_INDELS)))
        )
    assert replay == live
    (usage,) = run.report()
    assert (usage.stored, usage.live) == (len(_INDELS), 0)


def test_raw_only_010_store_explains_the_withhold_then_keeps_the_live_anchor(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / "answers.sqlite3"
    rsid = "rs8176719"
    record = {"mappings": [_INDELS[rsid]]}
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE answers (
            source TEXT NOT NULL, release TEXT NOT NULL, request_key TEXT NOT NULL,
            answer TEXT NOT NULL, absent INTEGER NOT NULL, stored_at TEXT NOT NULL,
            PRIMARY KEY (source, release, request_key)
        ) WITHOUT ROWID""")
        db.execute(
            "INSERT INTO answers VALUES (?, ?, ?, ?, 0, CURRENT_TIMESTAMP)",
            (DEFAULT_REST_ENDPOINT, "ensembl_116", f"/variation/human/{rsid}", json.dumps(record)),
        )
    with answer_run(path), closing(_store_resolver(SequenceProxy(offline=True), replay=True)) as resolver:
        assert resolver.resolve_rsid(rsid) == (None, "ensembl-rest")
        hint = VariantHint(rsid=rsid)
        _lookup_live_loci(hint, rsid, LookupClients(ensembl=resolver))
    assert any(
        "stored answer predates the anchored form and needs a sequence read" in finding.message
        and rsid in finding.message
        and "Ensembl REST" in finding.message
        for finding in hint.findings
    )
    assert {finding.message for finding in hint.findings} <= set(caplog.messages)
    with answer_run(path), closing(_store_resolver(_reference(), replay=True)) as resolver:
        live = resolver.resolve_rsid(rsid)
    assert live == (_loci_from_rest(record, _read_base)[0], "ensembl-rest")
    with answer_run(path), closing(_store_resolver(SequenceProxy(offline=True), replay=True)) as resolver:
        assert resolver.resolve_rsid(rsid) == live


@pytest.mark.parametrize("failure", [FileNotFoundError, httpx.ReadError])
def test_raw_only_anchor_read_failure_reports_the_stored_subject(
    tmp_path: Path, failure: type[Exception], caplog: pytest.LogCaptureFixture
) -> None:
    rsid = "rs8176719"
    store = AnswerStore(tmp_path / "answers.sqlite3")
    record = {"mappings": [_INDELS[rsid]]}
    store.write(DEFAULT_REST_ENDPOINT, "ensembl_116", {f"/variation/human/{rsid}": (record, False)})
    sequences = Mock(spec=SequenceProxy)
    sequences.subsequence.side_effect = failure("anchor unavailable")
    with answer_run(store), closing(_store_resolver(sequences, replay=True)) as resolver:
        assert resolver.resolve_rsid(rsid) == (None, "ensembl-rest")
    assert any(
        "stored answer predates the anchored form and needs a sequence read" in line
        and rsid in line
        and DEFAULT_REST_ENDPOINT in line
        for line in caplog.messages
    )


@pytest.mark.parametrize("identity", ["assembly", "accession"])
def test_changed_reference_identity_requires_a_new_anchor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, identity: str
) -> None:
    path = tmp_path / "answers.sqlite3"
    rsid = "rs8176719"
    with answer_run(path), closing(_store_resolver(_reference(), replay=False)) as resolver:
        live = resolver.resolve_rsid(rsid)
    # Change just one component of the binding, at the same Ensembl release and raw mapping.
    if identity == "accession":
        new_accession = refget_accession(_DELETION["seq_region_name"])
        monkeypatch.setattr(
            "just_dna_enricher.ensembl.refget_accession", lambda chrom, build="GRCh38": new_accession
        )
    else:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "UPDATE answers SET answer=json_set(answer, '$.assembly', 'GRCh37') "
                "WHERE json_extract(answer, '$.assembly')='GRCh38'"
            )
    with answer_run(path), closing(_store_resolver(SequenceProxy(offline=True), replay=True)) as resolver:
        assert resolver.resolve_rsid(rsid) == (None, "ensembl-rest")
    assert any(
        "stored anchor belongs to a different reference and needs a sequence read" in line
        and rsid in line
        and "Ensembl REST" in line
        for line in caplog.messages
    )
    changed = Mock(spec=SequenceProxy)
    changed.subsequence.return_value = "A"
    with answer_run(path), closing(_store_resolver(changed, replay=True)) as resolver:
        fresh = resolver.resolve_rsid(rsid)
    assert fresh == (_loci_from_rest({"mappings": [_INSERTION]}, lambda chrom, pos: "A")[0], "ensembl-rest")
    assert live != fresh
    with answer_run(path), closing(_store_resolver(SequenceProxy(offline=True), replay=True)) as resolver:
        assert resolver.resolve_rsid(rsid) == fresh


def test_an_answer_with_every_locus_withheld_is_unchecked_not_empty() -> None:
    """The fourth outcome: `None` loci WITH a source. `[]` would read as "Ensembl has no locus"."""
    resolver = EnsemblResolver()
    resolver._read_base = _unreadable
    resolver._client = httpx.Client(transport=_rest_only({"mappings": [_INSERTION]}))
    assert resolver.resolve_rsid("rs8176719") == (None, "ensembl-rest")


# ── RM273: the registry's anchor is HGVS's 3'-most point; a written row is left-aligned ───────────
#
# GRCh38 bases read from Ensembl's sequence endpoint on 2026-09-27, 1-based inclusive.
_CHR4 = (87310220, "TGGGTGTTCTGTGCTGTACTTACTTCTGTAG")
_CHR2 = (166204460, "CCAAGGTAAAGAAACAAACAAAAAATAAATG")


def _window_over(chrom_seqs: dict[str, tuple[int, str]]):
    def read_window(chrom: str, start: int, end: int) -> str | None:
        first, seq = chrom_seqs[chrom]
        if start < first or end >= first + len(seq):
            return None
        return seq[start - first : end - first + 1]

    return read_window


def _apply(first: int, seq: str, pos: int, ref: str, alt: str) -> str:
    """The haplotype a VCF record spells over a reference window: the event equality check."""
    i = pos - first
    assert seq[i : i + len(ref)] == ref
    return seq[:i] + alt + seq[i + len(ref) :]


def test_rs72613567_is_moved_to_vcf_spelling(recorded_alignment_window: None) -> None:
    read = _window_over({"4": _CHR4})
    assert _left_align("4", 87310241, "A", "AA", read) == ("4", 87310240, "T", "TA")
    assert _apply(*_CHR4, 87310241, "A", "AA") == _apply(*_CHR4, 87310240, "T", "TA")


def test_an_unreadable_window_withholds_rather_than_guessing() -> None:
    assert _left_align("4", 87310241, "A", "AA", lambda _c, _s, _e: None) is None


def test_rs77944059_deletion_moves_to_the_leftmost_equivalent(recorded_alignment_window: None) -> None:
    """RM273 named 166204473 as the left-aligned spelling; the reference says 166204470."""
    read = _window_over({"2": _CHR2})
    left = _left_align("2", 166204477, "ACAAA", "A", read)
    assert left == ("2", 166204470, "GAAAC", "G")
    haplotype = _apply(*_CHR2, 166204477, "ACAAA", "A")
    assert _apply(*_CHR2, 166204470, "GAAAC", "G") == haplotype
    assert _apply(*_CHR2, 166204473, "ACAAA", "A") == haplotype  # also equivalent, just not leftmost


def test_an_already_left_aligned_row_is_unchanged(recorded_alignment_window: None) -> None:
    read = _window_over({"4": _CHR4})
    assert _left_align("4", 87310240, "T", "TA", read) == ("4", 87310240, "T", "TA")
