import os
import subprocess
from pathlib import Path

import pytest


def get_reveal_message(filename: str) -> str:
    file_path = Path(__file__).parent / filename

    env = os.environ.copy()
    src_path = os.path.abspath("src")
    env["MYPYPATH"] = src_path
    env["PYTHONPATH"] = src_path

    result = subprocess.run(
        ["zmypy", file_path],
        capture_output=True,
        text=True,
        env=env,
    )
    output = result.stdout + result.stderr

    for line in output.splitlines():
        if "note: Revealed type is" in line:
            return line.partition("Revealed type is ")[2]

    pytest.fail(f"Could not find reveal_type output in zuban output: {output}")


@pytest.mark.skip("Does not return complete information")
def test_decorator() -> None:
    reveal_msg = get_reveal_message("decorator.py")
    # Note: get_zuban_type currently only returns the FIRST reveal_type.

    assert "name: builtins.str" in reveal_msg
    assert "age: builtins.int =" in reveal_msg
    assert "bio: builtins.str | None =" in reveal_msg


@pytest.mark.skip("Does not return complete information")
def test_model() -> None:
    reveal_msg = get_reveal_message("model.py")
    # Note: get_zuban_type currently only returns the FIRST reveal_type.

    assert "title: builtins.str" in reveal_msg
    assert "description: builtins.str | None =" in reveal_msg
