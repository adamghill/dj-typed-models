"""Run type checkers on example models, because what they report is what users of the library see."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLE = Path(__file__).parent / "examples" / "usage.py"
BIN = Path(sys.executable).parent

COMMANDS = {
    "mypy": ["mypy", "--python-executable", sys.executable],
    "pyright": ["pyright", "--pythonpath", sys.executable, "--outputjson"],
    "ty": ["ty", "check", "--python", sys.prefix, "--output-format", "concise"],
}


def get_expected_lines(checker: str) -> set[int]:
    lines = set()

    for number, line in enumerate(EXAMPLE.read_text().splitlines(), start=1):
        marker = re.search(r"  # error(?:: (.+))?$", line)

        if marker and (marker[1] is None or checker in marker[1].split(", ")):
            lines.add(number)

    return lines


def get_reported_lines(checker: str) -> set[int]:
    program, *args = COMMANDS[checker]
    result = subprocess.run(
        [BIN / program, *args, EXAMPLE], capture_output=True, text=True, check=False
    )

    if checker == "pyright":
        diagnostics = json.loads(result.stdout)["generalDiagnostics"]
        return {d["range"]["start"]["line"] + 1 for d in diagnostics if d["severity"] == "error"}

    lines = re.findall(r"usage\.py:(\d+)(?::\d+)?: error", result.stdout)
    assert lines, result.stdout + result.stderr

    return {int(line) for line in lines}


@pytest.mark.parametrize("checker", COMMANDS)
def test_only_expected_lines_are_reported(checker):
    assert get_reported_lines(checker) == get_expected_lines(checker)
