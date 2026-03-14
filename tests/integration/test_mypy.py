import subprocess
from pathlib import Path

import pytest


def get_reveal_message(filename: str) -> str:
    file_path = Path(__file__).parent / filename

    result = subprocess.run(["mypy", file_path], capture_output=True, text=True)
    # mypy outputs to stdout by default for these notes
    output = result.stdout + result.stderr

    for line in output.splitlines():
        if "note: Revealed type is" in line:
            return line.partition("Revealed type is ")[2]

    pytest.fail("Could not find reveal_type output in mypy output")


def test_decorator() -> None:
    reveal_msg = get_reveal_message("decorator.py")

    assert "name: builtins.str" in reveal_msg
    assert "age: builtins.int =" in reveal_msg
    assert "bio: builtins.str | None =" in reveal_msg


def test_model() -> None:
    reveal_msg = get_reveal_message("model.py")

    assert "title: builtins.str" in reveal_msg
    assert "description: builtins.str | None =" in reveal_msg
