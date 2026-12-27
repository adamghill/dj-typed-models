import? '../django-lib-conventions/release.justfile'

src := "src/dj_typed_models"

# List commands
_default:
    just --list --unsorted --justfile {{ justfile() }}

# Set up .venv with the dev group (the latest Django) and install the git hooks
sync:
    uv sync
    uvx prek install

# Tests, including the type checker ones (in-memory SQLite)
test *ARGS:
    .venv/bin/python -m pytest {{ ARGS }}

# The lines and branches the tests miss: test them, delete them, or leave them on purpose
coverage *ARGS:
    .venv/bin/python -m pytest --cov=dj_typed_models {{ ARGS }}

# The CI matrix (python x django) locally, via nox + uv. e.g. `just matrix -s tests-3.13`
matrix *ARGS="-s tests":
    uvx nox {{ ARGS }}

# Lint Python
lint:
    .venv/bin/ruff check src tests conftest.py noxfile.py
    .venv/bin/ruff format --check src tests conftest.py noxfile.py

# Format Python
fmt:
    .venv/bin/ruff format src tests conftest.py noxfile.py
    .venv/bin/ruff check --fix src tests conftest.py noxfile.py

# Type-check the package code with ty (tests are left out: Django's dynamic attributes)
type *ARGS="src":
    .venv/bin/ty check {{ ARGS }}

# Lint, type-check and test: run before you commit
check: lint type test

# Build the sdist and wheel into dist/
build:
    rm -rf dist && uv build
