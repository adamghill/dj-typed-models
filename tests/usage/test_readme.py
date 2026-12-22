"""Run the examples in the README."""

import re
import sys
import textwrap
from pathlib import Path

import pytest

import tests.readme_app as readme_app
from dj_typed_models import TypedModelError

README = Path(__file__).parents[2] / "README.md"
IMPORTS = "from dj_typed_models import *\n"


def get_examples():
    text = README.read_text()

    for match in re.finditer(r"^```python\n(.*?)^```$", text, re.DOTALL | re.MULTILINE):
        line = text[: match.start()].count("\n") + 2
        yield pytest.param(match[1], line, id=f"line-{line}")


@pytest.mark.parametrize(("source", "line"), get_examples())
def test_example(source, line, monkeypatch):
    # The models belong to this app, and each example starts without the models of the others
    monkeypatch.setitem(sys.modules, "tests.readme_app.models", readme_app)
    namespace = {"__name__": "tests.readme_app.models"}
    exec(IMPORTS, namespace)
    code = compile(textwrap.dedent(source), str(README), "exec", dont_inherit=True)

    if "class Wrong(" in source:
        with pytest.raises(TypedModelError):
            exec(code, namespace)
    else:
        exec(code, namespace)


def test_examples_are_found():
    assert len(list(get_examples())) > 10
