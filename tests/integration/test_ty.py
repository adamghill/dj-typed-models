import json
import subprocess
from pathlib import Path

import pytest


def get_reveal_message(filename: str, object_name: str) -> str:
    file_path = Path(__file__).parent / filename

    result = subprocess.run(
        ["ty", "check", "--output-format", "gitlab", file_path],
        capture_output=True,
        text=True,
    )
    output = json.loads(result.stdout)

    for diagnostic in output:
        if diagnostic.get("check_name") == "revealed-type":
            return diagnostic.get("description", "")

    pytest.fail(f"Could not find reveal_type output for {object_name}")


def test_decorator() -> None:
    reveal_msg = get_reveal_message("decorator.py", "DecoratedModel.__init__")

    assert "name: str" in reveal_msg
    assert "age: int = 10" in reveal_msg
    assert "bio: str | None = None" in reveal_msg


def test_model() -> None:
    reveal_msg = get_reveal_message("model.py", "BaseClassModel.__init__")

    assert "title: str" in reveal_msg
    assert 'description: str | None = "No description"' in reveal_msg
