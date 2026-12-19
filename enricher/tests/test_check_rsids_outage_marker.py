"""RM529: an archive answer survives an outage and says which check ran."""

from pathlib import Path

import pytest
from just_dna_enricher.eutils import EutilsError
from just_dna_enricher.identifiers import IdentifierUnavailable, check_rsids, classify_rsid

from enricher.tests.test_dbsnp_history import _ESUMMARY, _UNSUPPORTED, _RecordedSnp, _SnpOutage, targets
from enricher.tests.test_dbsnp_history import history as history


def test_every_history_answer_marks_the_outage(history: Path) -> None:
    merged = "rs869312410"
    answers = check_rsids([merged, _UNSUPPORTED], client=_SnpOutage(), dbsnp_history_cache=history)
    assert {(s.rsid, s.state, s.current) for s in answers} == {
        (merged, "merged", targets(merged)[0]),
        (_UNSUPPORTED, "withdrawn", None),
    }
    assert all(s.live_asked is False for s in answers)
    assert all(s.warning is None for s in answers)


def test_answered_batch_includes_history_confirmed_withdrawal(history: Path) -> None:
    answers = check_rsids([_UNSUPPORTED, "rs334"], client=_RecordedSnp(), dbsnp_history_cache=history)
    assert {(s.rsid, s.state) for s in answers} == {(_UNSUPPORTED, "withdrawn"), ("rs334", "live")}
    assert all(s.live_asked is True for s in answers)


def test_no_batch_has_no_marker(history: Path) -> None:
    status = classify_rsid(_UNSUPPORTED, _ESUMMARY[_UNSUPPORTED[2:]], dbsnp_history_cache=history)
    assert status.live_asked is None


def test_partial_history_still_raises(history: Path) -> None:
    with pytest.raises(IdentifierUnavailable) as caught:
        check_rsids([_UNSUPPORTED, "rs334"], client=_SnpOutage(), dbsnp_history_cache=history)
    assert isinstance(caught.value.__cause__, EutilsError)
