"""CLI tests can match flag names in plain output and wrapped phrases through `cli_text()`.

**RM233.** This is the guard over the root `conftest.py`, which pins `TERM=dumb` for the
suite. Without it the colour pin is an unexplained side effect that a later cleanup deletes, and the
failure returns as a red `main` on a green local run — which is exactly how it was found.

It asserts the property rather than the mechanism: that the text a CLI test matches against is plain.
Demonstrated against the bug — under `FORCE_COLOR=1` and before the pin, `check-identifiers --help`
renders `--use` as three ANSI spans and the first assertion here fails.
"""

import re
from collections.abc import Callable
from pathlib import Path

import pytest
from just_dna_enricher.cli import app
from just_dna_enricher.verification import examples
from typer import rich_utils
from typer.testing import CliRunner, Result

#: A CSI escape sequence — what rich emits to colour a span, and what makes `'--use' in output` false
#: for a flag that is right there in the text.
_ANSI = re.compile(r"\x1b\[[0-9;]*m")

#: The width the tests below are drawn at, whatever the terminal that runs them.
_BOX_WIDTH = 80


@pytest.fixture
def box_width(monkeypatch: pytest.MonkeyPatch) -> int:
    """Pin the width rich draws at (RM312). `MAX_WIDTH` outranks `COLUMNS`, and typer fills it from
    `TERMINAL_WIDTH` at import, so this one pin covers both; it raises if typer renames the constant."""
    monkeypatch.setattr(rich_utils, "MAX_WIDTH", _BOX_WIDTH)
    return _BOX_WIDTH


def test_cli_help_output_carries_no_escape_codes() -> None:
    result = CliRunner().invoke(app, ["check-identifiers", "--help"])
    assert result.exit_code == 0
    found = _ANSI.findall(result.output)
    assert not found, (
        "rendered CLI output carries ANSI escapes, so any assertion over a phrase in it is a lottery — "
        f"the root conftest.py's TERM=dumb pin has stopped working ({len(found)} escapes: {examples(found)!r})"
    )


@pytest.mark.usefixtures("box_width")
def test_a_flag_name_survives_rendering_whole() -> None:
    """The precise thing that broke: rich styles `-` and `-use` as separate spans.

    Drawn at a pinned width, since a 40-column terminal abbreviates `--strict` to `--stri…`."""
    result = CliRunner().invoke(app, ["check-identifiers", "--help"])
    assert "--use" in result.output, "a flag the command declares is unfindable in its own --help"
    assert "--strict" in result.output


def test_a_wrapped_diagnostic_is_matchable_through_cli_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, box_width: int, cli_text: Callable[[Result], str]
) -> None:
    """The second half of RM233 exercises a phrase split by the error box.

    `--source acmg=<missing file>` is refused before anything downloads, and the wording is the part an
    operator acts on (`@warning-text-is-api`). The missing name sets the phrase's position in the
    sentence. At 76 characters in an 80-column box, rich splits the phrase with `│` and padding.
    Pin both inputs to reproduce the raw match that went red on CI wherever pytest runs.
    """
    monkeypatch.chdir(tmp_path)
    missing = "x" * 76
    result = CliRunner().invoke(app, ["cache", "rebuild", "--source", f"acmg={missing}"])
    assert result.exit_code != 0
    widest = max(map(len, result.output.splitlines()))
    assert widest == box_width, "the Typer error-box width pin stopped working"

    assert "nothing will fetch it" in cli_text(result)
    # And the raw output does NOT contain it, which is why the helper has to exist rather than being a
    # tidy-up. If this ever starts holding, the box stopped wrapping and the helper's reason is gone.
    assert "nothing will fetch it" not in result.output


def test_every_command_group_says_what_it_is_in_the_root_help() -> None:
    """RM487: `ipd-imgt-hla` shipped with no help text, so the root `--help` listed it blank. Walks every group
    the root app registers, so the next one cannot ship without a line saying what it is."""
    blank = [
        group.name
        for group in app.registered_groups
        if not (group.help or (group.typer_instance and group.typer_instance.info.help))
    ]
    assert app.registered_groups, "the root app registers no command group, so this walk checks nothing"
    assert blank == [], f"command groups with no help text in the root --help: {blank}"
