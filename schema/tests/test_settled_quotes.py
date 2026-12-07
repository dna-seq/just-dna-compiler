"""The public settling rule for callers reading a pre-0.11 literature row."""

from just_dna_format.base import field_first_seen
from just_dna_format.literature import LiteratureRow, settled_quotes


def test_a_legacy_fulltext_row_and_three_positional_arguments_settle_only_hits() -> None:
    row = LiteratureRow(pmid="36474045", quote_source="fulltext", quotes_authored=2, quotes_found=1)
    assert (
        settled_quotes(row.quotes_authored, row.quotes_found, row.quote_source) == row.quotes_checked() == 1
    )
    assert field_first_seen(LiteratureRow)["supplementary_files"] == "0.11.0"
    assert settled_quotes(2, 1, "fulltext", supplementary_files=False) == 2
    assert settled_quotes(2, None, "fulltext", supplementary_files=False) == 0
    assert settled_quotes(2, 1, "abstract", supplementary_files=False) == 1
