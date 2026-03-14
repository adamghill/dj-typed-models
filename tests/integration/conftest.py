import os

import pytest


def pytest_collection_modifyitems(items):
    dir_path = os.path.dirname(os.path.abspath(__file__))
    for item in items:
        if os.path.abspath(item.fspath).startswith(dir_path):
            item.add_marker(pytest.mark.integration)
