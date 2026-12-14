#!/usr/bin/env python3
"""The static half of D6: no raw value reaches a key (RM543).

Runs mypy over the three packages and fails on any error that names one of the keying layer's
normalized types (`just_dna_format.keys.KEY_TYPES`): a `str`, `float` or other raw value passed where a
`KeyPart` or `RowKey` is required. The packages carry other mypy errors from before this gate (they
were never type-checked), and those are not this gate's to judge; only an error about a key fails it.
A normalized type constructed outside `keys.py` is the AST guard's to refuse
(`schema/tests/test_keys.py`), since a type checker accepts `KeyText(raw)` anywhere.
"""

import re
import subprocess
import sys

from just_dna_format.keys import KEY_TYPES

PACKAGES = ["schema/src/just_dna_format", "compiler/src/just_dna_compiler", "enricher/src/just_dna_enricher"]
KEY_ERROR = re.compile(r"\b(" + "|".join(KEY_TYPES) + r")\b")


def main() -> int:
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--no-error-summary",
            "--hide-error-context",
            "--check-untyped-defs",
            *PACKAGES,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if run.returncode not in (0, 1):
        sys.stderr.write(run.stdout + run.stderr)
        return run.returncode
    findings = [line for line in run.stdout.splitlines() if ": error:" in line and KEY_ERROR.search(line)]
    for line in findings:
        print(line)
    print(f"key type gate: {len(findings)} error(s) naming a normalized key type")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
