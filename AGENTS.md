# AI Agent Guide: dj-typed-models

This document provides essential context for AI agents working on `dj-typed-models`. It outlines the architecture, key implementation patterns, and testing strategies to ensure consistency and correctness.

## Project Overview

`dj-typed-models` allows defining Django ORM models using Python type hints. It automatically converts these hints into standard Django model fields at class creation time.

## Core Architecture

### 1. `TypedModelBase` Metaclass
Located in `src/dj_typed_models/models.py`, `TypedModelBase` is the heart of the library. It inherits from `django.db.models.base.ModelBase`.

- **Class Creation**: It intercepts `__new__` to process annotations before Django's own metaclass takes over.
- **Annotation Processing**: It uses `process_annotations` to convert type hints into Django fields.
- **Python 3.14+ Support**: It handles deferred annotations (PEP 649) via `__annotate_func__`.

### 2. `dataclass_transform`
Both `TypedModelBase` and the `@model` decorator are decorated with `@typing.dataclass_transform(kw_only_default=True)`. This is CRITICAL for IDE intellisense (Pyright, Pylance, etc.), as it tells the language server to treat these classes as if they were dataclasses, generating proper `__init__` signatures from the fields.

### 3. Field Mapping Logic
The logic for mapping Python types to Django fields is in `src/dj_typed_models/utils.py:get_django_field`.

- **Recursive Extraction**: It handles `Optional[T]`, `T | None`, and `Annotated[T, ...]`.
- **Defaults**: It respects standard Python default assignments (e.g., `name: str = "default"`).
- **Fallbacks**: It defaults to `CharField` for unknown types.

## Key Implementation Patterns

### Using `Annotated` for Field Options
In `src/dj_typed_models/fields.py`, we define "Safe Fields" like `Char`, `Integer`, etc. These are not real types but helpers that return `Annotated`.

```python
# Returns Annotated[str, FieldParams(max_length=255)]
name: Char(max_length=255)
```

The `FieldParams` object is then extracted by `get_django_field` to populate Django field arguments.

### The `@model` Decorator
Defined in `src/dj_typed_models/decorators.py`, this decorator allows defining models without inheriting from `dj_typed_models.models.Model`. It dynamically creates a new class inheriting from `django.db.models.Model` and uses `TypedModelBase`.

## Testing Strategy

The project uses `pytest` and places a heavy emphasis on integration with type checkers.

- **Type Checker Tests**: `tests/integration/` contains tests that run `pyright`, `mypy`, and others against sample files to verify that intellisense and type checking work as expected.
- **Cwd Awareness**: Many tests rely on running from the project root to correctly pick up configuration (like `pyproject.toml`).

## Testing Guidelines

### Directory Structure

All test files must be organized under subdirectories named after the namespace/module they test:

```
tests/
├── fields/           # Field-related tests
│   ├── test_scalar.py
│   ├── test_string.py
│   └── test_foreign_key.py
├── meta/             # Meta configuration tests
│   └── test_app_label.py
├── validation/       # Error handling tests
│   └── test_annotation_mismatch.py
└── integration/      # Type checker integration tests
```

### Test Organization Principles

1. **One thing per test**: Each test function verifies exactly one behavior with a clear, descriptive name:
   - ✅ Good: `test_char_field_creates_charfield_with_max_length()`
   - ❌ Bad: `test_scalar_field_sentinels()` (tests too many things)

2. **Flat functions over classes**: Use pytest functions instead of class-based organization:
   - ✅ Good: `def test_something(): ...`
   - ❌ Bad: `class TestSomething: def test_method(self): ...`

3. **File naming**: Name files after what they test:
   - ✅ Good: `tests/fields/test_scalar.py`
   - ❌ Bad: `tests/test_fields.py` (too broad)

4. **Integration tests stay separate**: Keep type checker tests in `tests/integration/`

## Common Tasks for Agents

- **Adding a New Field Type**: Update `get_django_field` in `utils.py` and add a corresponding helper in `fields.py` if needed.
- **Debugging Intellisense**: Check if `dataclass_transform` is being applied correctly and verify if the field is correctly represented in the `__annotations__` or `FieldParams`.
- **Handling Meta Options**: Use `inject_meta_options` in `utils.py` to ensure options passed via decorators or base classes are correctly merged into the inner `Meta` class.

## Gotchas

- **Django's `ModelBase`**: Always ensure `super().__new__` is called at the end of metaclass processing to let Django finish its setup (attaching managers, etc.).
- **Recursion**: When modifying or inheriting from `Model`, be careful not to trigger circular references in the metaclass.
