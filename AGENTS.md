# AGENTS.md

`dj-typed-models` defines Django models with Python type annotations. The annotation is the Python
type, and the value is configuration.

It's experimental, and it's about developer experience rather than speed: what an editor or type
checker shows, and how clear an error is, matter most.

## Conventions

Follows [django-lib-conventions](https://github.com/adamghill/django-lib-conventions)
(`../django-lib-conventions/docs/conventions.md`), and not dj-bebop's layer for drop-in libraries.
What's different here:

- There are no benchmarks. The work happens once, when a class is created.
- pyright and mypy are development dependencies, because `tests/integration` runs them on example
  models. `just type` still checks `src` with ty only.
- Tests are grouped by topic in `tests/<topic>/` instead of `tests/unit/`.
- CI runs only when started by hand until the repo is public.

```bash
just sync    # .venv and the git hooks
just check   # lint, type-check and test: run before you commit
just matrix  # every supported Python and Django
```

## How it works

`TypedModelBase.__new__` in `models.py` runs before Django's `ModelBase` and changes the class's
attributes:

1. `annotations.py` evaluates the annotations. References to models that don't exist yet become
   `ForwardRef`.
2. `_extract_field_docstrings` in `models.py` reads the source file for `help_text`.
3. `process_annotations` in `utils.py` parses each annotation once into a `FieldAnnotation`, then
   creates the field, or checks and completes the one from a helper.
4. `inject_meta_options` in `utils.py` merges class arguments into `Meta`.

The helpers in `fields.py` return a real Django field, but their return type is the Python type, so
that `name: str = Char()` is valid to a type checker. A relationship helper without a target uses
the `__unset__` placeholder until step 3.

## Rules

- **Never lose a field or option silently.** Raise `TypedModelError` with the model and field name.
- **A typed model equals the plain Django model it replaces**, including field order and
  migrations. `tests/usage/test_plain_django.py` compares them.
- **Type checkers must agree with `tests/integration/examples/usage.py`.** A change to a helper's
  signature or to `TypedModel` needs an example there.
- **Every README example runs as a test.** One that defines a class named `Wrong` must raise
  `TypedModelError`.

To support another type, add it to `_TYPE_TO_FIELD` in `utils.py`. To add a helper, add it to
`fields.py`, `__init__.py`, `_FIELD_TO_TYPES` in `utils.py`, and the README.

## Django and Python internals

Check these for each new release:

- `ModelBase.__new__`: how it inherits `Meta`, and that it passes class arguments on
- `Field.creation_counter`: field order
- `Field.remote_field.model` and `ManyToManyRel.symmetrical`: set after the field is created
- `Field.from_db_value`, `to_python` and `value_from_object`: set on the instance of an enum field
- `Field.default`, `null`, `blank`, `choices` and `help_text`: set after the field is created
- `annotationlib.get_annotate_from_class_namespace`, and the code and closure of `__annotate__`
  functions, including its `__classdict__` cell (Python 3.14+)

## Tests

- One behaviour per test, in a flat function with a name that describes it.
- Name a file after what it tests, in a folder for the topic: `tests/fields/test_enum.py`.
- `tests/shop` is an app with migrations. After you change its models, change `plain_models.py`
  too, and recreate the migration.
- Decisions are recorded in `docs/adr/`.
