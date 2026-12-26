# DX Hardening Plan

> **Finished, and kept for history.** The code samples no longer match the library. The current rules are in `AGENTS.md`, and the decisions in [`docs/adr/`](../adr/README.md).

Goal: catch as many model-definition errors as possible **at IDE-time** (via type checkers) and **at class-creation time** (via the metaclass), with clear, actionable error messages. No custom type-checker plugin.

## Background

The current API uses value-side sentinels with `cast(T, field)` so:

```python
name: str = Char(max_length=50)       # type checker sees str = str
author: Author = ForeignKey(...)      # type checker sees Author = Any
```

The annotation does the heavy lifting at runtime; the helper provides config and (some) type info. This works but has several escape hatches that silently produce broken Django fields. This plan tightens those.

---

## Phase 1 — Runtime validation in the metaclass (highest ROI)

Implement in `src/dj_typed_models/utils.py` inside `process_annotations`. All errors should raise `TypeError` or a new `TypedModelError` with the offending model name, field name, annotation, and helper for fast debugging.

### 1.1 Annotation / helper compatibility check

Maintain a mapping from Django field class → expected Python annotation type(s):

```python
_FIELD_TO_PYTYPES: dict[type[models.Field], tuple[type, ...]] = {
    models.CharField: (str,),
    models.TextField: (str,),
    models.EmailField: (str,),
    models.URLField: (str,),
    models.SlugField: (str,),
    models.GenericIPAddressField: (str,),
    models.IntegerField: (int,),
    models.BigIntegerField: (int,),
    models.SmallIntegerField: (int,),
    models.PositiveIntegerField: (int,),
    models.PositiveSmallIntegerField: (int,),
    models.PositiveBigIntegerField: (int,),
    models.BooleanField: (bool,),
    models.FloatField: (float,),
    models.DecimalField: (decimal.Decimal,),
    models.DateTimeField: (datetime.datetime,),
    models.DateField: (datetime.date,),
    models.TimeField: (datetime.time,),
    models.DurationField: (datetime.timedelta,),
    models.UUIDField: (uuid.UUID,),
    models.BinaryField: (bytes,),
    models.JSONField: (dict, list),
}
```

When a `models.Field` value is found alongside an annotation, unwrap `T | None` then check `type(value)` against the expected set. Raise:

```
TypedModelError: Field 'Post.name' annotation 'int' is incompatible with Char() (CharField).
Expected one of: str
```

**Skip** for `ForeignKey`/`OneToOne`/`ManyToManyField` (handled in 1.2).

### 1.2 Relationship target must be a Model

When the value is a relationship field, the annotation must reduce (after `| None` and `list[]` unwrapping) to a `models.Model` subclass. If not, raise:

```
TypedModelError: Field 'Post.author' is a ForeignKey but annotation 'str' is not a Model subclass.
```

For `ManyToManyField`, require the annotation be `list[Model]`:

```
TypedModelError: Field 'Post.tags' is a ManyToManyField but annotation 'list[str]' must be list[Model].
```

### 1.3 Unresolved `__unset__` after patching

After `_extract_relation_target` runs, if `remote_field.model` is still the placeholder string, raise instead of letting Django blow up later:

```
TypedModelError: ForeignKey 'Post.author' could not infer target model from annotation.
Pass an explicit model to ForeignKey(Author, ...) or use a proper Model annotation.
```

### 1.4 Helper assigned without a type annotation

A bare `name = Char()` with no annotation must error — we cannot determine the Python type, and silent fallback hides bugs:

```
TypedModelError: Field 'Post.name' uses Char() but has no type annotation.
Add an annotation: name: str = Char(...)
```

Detection: in `convert_unannotated_fields`, refuse to auto-annotate when the value is a Django field of a "scalar helper" origin (track via a flag set on the field, e.g. `field._dj_typed_models_helper = True`).

### 1.5 Default value must match annotation

When `default=` is passed to a scalar helper, validate it at field construction time. Two options:

- **Option A (preferred):** Restrict the `default` parameter type per helper. `Integer(default=int)`, `Char(default=str)`, etc. — caught by type checkers. See Phase 2.4.
- **Option B (runtime backstop):** In the helper, if `default is not _NOTSET` and `not isinstance(default, expected_type)`, raise.

Do **both**: Phase 2 covers the static side; this covers the runtime side for `Any`-typed values.

### 1.6 Forward references

When the annotation is a string (forward reference) and we're processing a relationship, resolve it via the model's `__module__` globals before falling back. If resolution fails, raise rather than silently producing a CharField.

```
TypedModelError: ForeignKey 'Post.author' annotation "Author" could not be resolved.
Make sure Author is importable at class-creation time, or pass the class explicitly: ForeignKey(Author, ...).
```

### 1.7 Unknown annotation → no silent CharField fallback

Currently `get_django_field` returns `CharField(max_length=255)` for anything it doesn't recognize. Change to raise `TypedModelError`:

```
TypedModelError: Field 'Post.weird' has annotation 'SomeCustomType' which is not a supported type.
Supported: str, int, float, bool, datetime.datetime, datetime.date, datetime.time,
decimal.Decimal, uuid.UUID, bytes, dict, list, enum.Enum subclass, Model subclass, list[Model].
Use an explicit Django field if needed: weird: str = models.CharField(...)
```

**Migration concern:** this is a breaking change for anyone relying on the fallback. Mitigation: ship behind `STRICT_MODE=True` default on `TypedModelBase`, with `STRICT_MODE=False` opt-out for one release, then remove.

### 1.8 New error class

Introduce `dj_typed_models.errors.TypedModelError(TypeError)` so users can catch it specifically. Include attributes: `model_name`, `field_name`, `annotation`, `value` for programmatic inspection.

---

## Phase 2 — Static (IDE-time) improvements

### 2.1 `TypeVar` on relationship helpers

Currently:
```python
def ForeignKey(...) -> Any: ...
```

Change to:
```python
_M = TypeVar("_M", bound=models.Model)

@overload
def ForeignKey(to: type[_M], *, on_delete: Any = ..., ...) -> _M: ...
@overload
def ForeignKey(*, on_delete: Any = ..., ...) -> Any: ...
def ForeignKey(to=None, **kwargs): ...
```

Result:
- `ForeignKey(Author, on_delete=CASCADE)` is typed as `Author` — full enforcement.
- `ForeignKey(on_delete=CASCADE)` falls back to `Any` — annotation does the typing.

Same treatment for `OneToOne`. For `ManyToMany`, the no-arg form still returns `Any`; the explicit form returns `list[_M]` to match the annotation pattern.

### 2.2 `Literal` types on enum-like kwargs

Examples:
- `IPAddress(protocol: Literal["both", "IPv4", "IPv6"] = "both", ...)`
- `Decimal(...)` — `decimal_places` and `max_digits` already `int`, fine.

Audit every helper for kwargs that take a fixed set of string values and tighten them.

### 2.3 Strict `default` typing per helper

Right now every helper has `default: Any = _NOTSET`. Tighten to the Python type the helper represents:

```python
def Char(*, default: str | _NotProvided = _NOTSET, ...) -> str: ...
def Integer(*, default: int | _NotProvided = _NOTSET, ...) -> int: ...
def Decimal(*, default: decimal.Decimal | int | float | _NotProvided = _NOTSET, ...) -> decimal.Decimal: ...
def Boolean(*, default: bool | _NotProvided = _NOTSET, ...) -> bool: ...
def DateTime(*, default: datetime.datetime | _NotProvided = _NOTSET, ...) -> datetime.datetime: ...
# etc.
```

Define `_NotProvided` as a tiny sentinel class (not `Any`) so the union actually means something.

For helpers that accept callables (`default=uuid.uuid4`), broaden to `T | Callable[[], T] | _NotProvided`.

Caught at IDE-time: `Char(default=42)` becomes a red squiggle.

### 2.4 `Annotated` doesn't apply — skip

(The user explicitly rejected the Annotated style; mentioned only for completeness.)

### 2.5 `@dataclass_transform` audit

Verify each helper return type flows into the `__init__` generated by `dataclass_transform`. Spot-check by writing a `tests/integration/reveal_types.py` containing `reveal_type(MyModel(...))` calls and running pyright/mypy against it. Add to CI.

### 2.6 Public `__all__` reflects only intended public surface

Audit `dj_typed_models/__init__.py` — only re-export what is meant for users (helpers, `TypedModel`, `Model`, `TypedModelError`). Anything internal (`_field`, `_extract_relation_target`, etc.) stays private.

---

## Phase 3 — Tests

A regression test per error path. Use `pytest.raises(TypedModelError, match=...)`.

### 3.1 New test files

- `tests/test_validation_errors.py`
  - Annotation/helper mismatch (1.1)
  - Relationship with non-Model annotation (1.2)
  - Unresolved `__unset__` (1.3)
  - Helper without annotation (1.4)
  - Runtime default-type mismatch (1.5 backstop)
  - Unresolved forward reference (1.6)
  - Unsupported annotation (1.7)

- `tests/integration/test_reveal_types.py` (or expand existing)
  - `reveal_type(ForeignKey(Author, on_delete=CASCADE))` → `Author`
  - `reveal_type(Char(default="ok"))` → `str`
  - Negative: `Integer(default="bad")` is flagged by pyright (asserted via subprocess)
  - Negative: `Char(default=42)` is flagged

- `tests/integration/test_static_negative.py`
  - Spawn pyright over a temp file containing intentionally broken examples, parse output, assert specific diagnostics appear.

### 3.2 Update existing tests

Some existing tests rely on the silent CharField fallback (1.7). Audit and either fix the annotations or move them behind a strict-mode toggle until the breaking change ships.

---

## Phase 4 — Migration & docs

### 4.1 `STRICT_MODE` flag

Add `STRICT_MODE: bool = True` to `TypedModelBase` (class attr, overridable on a per-model basis via `Meta.strict_mode = False`). Controls only 1.7 (silent CharField fallback) — all other errors are unconditional because they signal real bugs.

Document deprecation timeline:
- v0.x: `STRICT_MODE=True` by default, opt-out available.
- v1.0: remove opt-out, fallback gone.

### 4.2 README updates

- New section "Validation & Errors" listing each `TypedModelError` cause and fix.
- Note that `Char()` etc. assert their default value matches the field type.
- Note `ForeignKey(Author, ...)` is preferred over `ForeignKey(...)` for full IDE typing.

### 4.3 CHANGELOG entries grouped by phase

---

## Phase 5 — Order of execution

1. Create `errors.py` with `TypedModelError`. (5 min)
2. Phase 1.4 — missing annotation (small, isolated). (15 min)
3. Phase 1.3 — unresolved `__unset__` (already detectable). (10 min)
4. Phase 1.2 — relationship target validation. (20 min)
5. Phase 1.1 — annotation/helper compatibility map. (30 min)
6. Phase 1.6 — forward references. (45 min, needs care)
7. Phase 1.5 — runtime default check backstop. (20 min)
8. Phase 1.7 — unknown annotation fallback (behind `STRICT_MODE`). (30 min)
9. Phase 2.3 — strict `default` typing per helper. (45 min, mechanical)
10. Phase 2.1 — `TypeVar` overloads on relationship helpers. (30 min)
11. Phase 2.2 — `Literal` audit. (20 min)
12. Phase 2.5 — `reveal_type` test harness. (45 min)
13. Phase 2.6 — `__all__` audit. (10 min)
14. Phase 3 — tests as you go for each item above.
15. Phase 4 — docs + CHANGELOG once Phase 1 + 2 stabilize.

Estimated total: ~6–8 hours of focused work.

---

## Phase 6 — DX features from the historical decorator tests

Patterns observed in `tests/decorators/test_typed_model.py` (preserved on the `feature/complex-implementation-preserved` branch) worth adopting for the metaclass API. Independent of the validation work in Phases 1–4 — these are positive DX features, not error surfacing.

### 6.1 Docstrings as `help_text` (high value, distinctive)

Allow a string literal directly after an annotated field to become its `help_text`:

```python
class Person(TypedModel):
    bio: str
    """Short biography shown on the profile page."""

    notes: str = Text()
    """Internal notes, not visible to the user."""
```

Implementation:
- The current code already looks for `__<name>_docstring__` keys in `attrs` during `process_annotations`, but nothing populates them. Wire up the producer.
- Producer: in `TypedModelBase.__new__`, parse the class body via `ast`. For each `AnnAssign` node, look at the next sibling statement; if it's `Expr(Constant(str))`, store it under `__<name>_docstring__`.
- Source acquisition: `inspect.getsource(cls)` won't work because the class is mid-construction. Use the frame from `sys._getframe()` or read from `attrs["__qualname__"]` + the calling module's source. Simpler alternative: walk the AST of the calling frame's source file once, cache per file.
- Edge cases: indentation, decorators, nested classes, multi-line docstrings — `textwrap.dedent` and `ast.get_docstring`-style extraction handle these.
- Fallback: if AST parsing fails (e.g. dynamically-generated class), skip silently rather than crash.

Tests:
- Single-line, multi-line, triple-quoted, with leading/trailing whitespace.
- Works on inherited fields when the docstring is on the parent.
- Doesn't break when the class is defined in a REPL / `exec()` (source unavailable → no `help_text`, no error).

### 6.2 `field: str | None = ""` → `null=True, blank=True`

An empty-string default on a `str`-typed field implies `blank=True`. Combined with `| None`, it also implies `null=True` (already inferred). Codify this:

```python
bio: str | None = ""     # null=True, blank=True
notes: str = ""          # null=False, blank=True
```

Implementation: in `process_annotations`, after computing the field, if the default is the empty string `""` and the field is a string-family field (`CharField`/`TextField`/etc.), set `blank = True` unless explicitly set otherwise.

Scope: limit to string fields. Don't extend to `[]` / `{}` for list/dict defaults — JSON defaults need a callable anyway.

### 6.3 Regression tests for already-working patterns

Add explicit tests so these don't regress silently:

- **`typing.Optional[T]` parity with `T | None`** — both produce `null=True`. Add to `tests/test_fields.py`.
- **Annotation IS a Django Field class** — `email: models.EmailField` instantiates with defaults.
- **Annotation IS a Django Field class + value is an instance** — value wins, annotation is informational.
- **Unannotated bare class reference** — `email = models.EmailField` should be auto-instantiated (current `convert_unannotated_fields` only handles instances; verify or extend).
- **Method preservation** — `__str__`, custom methods, `@classmethod`, `@property` survive class transformation.
- **`Meta` options pass through unmodified** — `db_table`, `ordering`, `verbose_name`, etc.
- **`metadata: dict` / `tags: list` → `JSONField`** — already works, add explicit assertion.

### 6.4 Future: `list` → PostgreSQL `ArrayField`

Not in this plan. Idea for later: a `dj_typed_models.contrib.postgres` module providing a `PostgresTypedModel` whose `list[T]` annotation maps to `ArrayField(base_field_for(T))` instead of `JSONField`. Opt-in via base class so it stays database-agnostic by default.

### 6.5 Execution order for Phase 6

1. **6.3 regression tests first** — establish the baseline, catch any current breakage. (~30 min)
2. **6.2 empty-string blank** — small change, big DX win. (~15 min + tests)
3. **6.1 docstring → help_text** — biggest, most distinctive feature. Prototype with `ast` parsing of the source file. (~2 hours including edge cases and graceful degradation)

---

## Phase 7 — Meta options as class keyword arguments

Goal: ergonomic typed Meta-option configuration without resorting to a decorator wrapper. Match the DX of `@typed_model(db_table=..., ordering=...)` from the historical branch while keeping a single source of truth (base class inheritance) and zero type-checker compromises.

### 7.1 Target API

```python
class Person(
    TypedModel,
    db_table="people",
    ordering=["name"],
    indexes=[models.Index(fields=["email"])],
    verbose_name="Person",
):
    name: str
    email: str
```

vs the current verbose form:

```python
class Person(TypedModel):
    name: str
    email: str

    class Meta:
        db_table = "people"
        ordering = ["name"]
        indexes = [models.Index(fields=["email"])]
        verbose_name = "Person"
```

Both must continue to work; class-kwargs are additive.

### 7.2 Why not a decorator

Considered: `@typed_model(db_table=..., ...)` decorator from the `feature/complex-implementation-preserved` branch.

Rejected because:
- A decorator that wraps the user class (`typed_model(cls) -> type[T]`) hides Django's `Model` ancestry from the type checker. `Person.objects`, `Person.DoesNotExist`, `instance.pk`, `instance.save()` all become unknown attributes.
- Python typing has no intersection types yet (`type[T & Model]`), so the return type can't honestly represent both the user's class and the injected Model parent.
- A decorator layered *on top of* `TypedModel` inheritance (the obvious workaround) runs **after** the metaclass has already built `_meta`. Mutating `Meta` post-facto is fragile.
- Class kwargs achieve the same ergonomics with no type-checker lies. Identical kwargs surface, one fewer line of boilerplate, decorator unnecessary.

### 7.3 Implementation

Plumbing is mostly already there:

- `TypedModelBase.__new__` already accepts `**kwargs` (verify).
- `inject_meta_options(attrs, kwargs)` already merges kwargs into `Meta` without overwriting existing values.
- Need to ensure the metaclass propagates class-kwargs from the class header into `__new__`. With `ModelBase` as the parent metaclass this requires care — Django's `ModelBase.__init_subclass__` does not pass kwargs through. Two viable strategies:
  - **(a)** Override `__init_subclass__` on `TypedModel` to capture kwargs into a class-level `_pending_meta_opts` attribute, then `inject_meta_options` reads from there during the next metaclass pass.
  - **(b)** Override `TypedModelBase.__init__` to receive kwargs (metaclass `__init__` signature accepts them), and merge into `_meta` directly there.

Option (b) is cleaner. Skeleton:

```python
class TypedModelBase(ModelBase):
    def __init__(cls, name, bases, attrs, **kwargs):
        super().__init__(name, bases, attrs)
        if kwargs:
            for k, v in kwargs.items():
                setattr(cls._meta, k, v)
```

But `_meta` post-construction mutation is risky — some options (e.g. `ordering`, `verbose_name_plural`, `indexes`) need to be present *during* `ModelBase.__new__`'s contribute-to-class phase, not after.

So in practice the kwargs must be injected into `attrs["Meta"]` **before** `super().__new__` runs. That happens in `__new__`, which does receive the class kwargs as the trailing parameter when present. The signature is:

```python
class TypedModelBase(ModelBase):
    def __new__(mcs, name, bases, attrs, **kwargs):
        # kwargs here = the class-level kwargs from the class header
        inject_meta_options(attrs, kwargs)
        # ... existing processing ...
        return super().__new__(mcs, name, bases, attrs)
```

Verify this signature works with `ModelBase` (which may itself swallow kwargs). If `ModelBase` complains, strip kwargs before calling `super().__new__` since they've already been folded into `attrs["Meta"]`.

### 7.4 Typed kwargs surface

Currently `__new__` accepts `**kwargs: Any` — no IDE autocomplete on the kwargs. To give users typed Meta options, expose a typed `__init_subclass__` on `TypedModel`:

```python
class TypedModel(models.Model, metaclass=TypedModelBase):
    def __init_subclass__(
        cls,
        *,
        abstract: bool | None = None,
        app_label: str | None = None,
        db_table: str | None = None,
        db_table_comment: str | None = None,
        db_tablespace: str | None = None,
        ordering: list[str] | None = None,
        verbose_name: str | None = None,
        verbose_name_plural: str | None = None,
        indexes: list[models.Index] | None = None,
        constraints: list[models.BaseConstraint] | None = None,
        unique_together: list[str] | list[list[str]] | None = None,
        permissions: list[tuple[str, str]] | None = None,
        default_permissions: list[str] | None = None,
        managed: bool | None = None,
        get_latest_by: str | list[str] | None = None,
        base_manager_name: str | None = None,
        default_manager_name: str | None = None,
        default_related_name: str | None = None,
        select_on_save: bool | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init_subclass__()
```

`__init_subclass__` only documents the surface for type checkers — the actual injection happens in `__new__`. The `**kwargs: Any` escape hatch covers third-party Meta options.

Verify: type checkers (pyright especially) honor `__init_subclass__` parameters as the kwargs accepted in the class header. Confirmed for pyright. Mypy support is partial — fallback is the runtime check.

### 7.5 Interaction with existing `Meta` class

When both forms are used:

```python
class Person(TypedModel, db_table="people"):
    class Meta:
        ordering = ["name"]
```

The existing `inject_meta_options` policy is "kwargs do not override `Meta` attributes already set". Keep this. Document it: **inner `Meta` wins** for conflicts.

### 7.6 Tests

Add `tests/test_class_kwargs.py`:

- Each Meta option as a class kwarg produces the correct `_meta` attribute.
- Inner `Meta` wins over class kwargs for the same option.
- Class kwargs combined with inner `Meta` (non-conflicting) both apply.
- `**kwargs` escape hatch passes through unknown options.
- Type-check assertion (pyright subprocess): `class Bad(TypedModel, db_table=42): ...` is flagged.

### 7.7 Documentation

- README: show class-kwargs as the primary way to set Meta options.
- Keep inner `Meta` examples for readers who prefer them or need it (e.g. dynamic Meta).
- Note that the historical decorator approach was rejected; class-kwargs supersede it.

### 7.8 Execution order

1. Verify `TypedModelBase.__new__` receives class kwargs from the header. (10 min spike)
2. Wire kwargs into `inject_meta_options` before `super().__new__`. (15 min)
3. Add typed `__init_subclass__` signature to `TypedModel`. (15 min)
4. Write tests in `tests/test_class_kwargs.py`. (30 min)
5. Update README. (15 min)
6. Add pyright subprocess test for typed Meta option validation. (30 min)

Estimated: ~2 hours.

---

## Out of scope (documented for future)

- Custom mypy/pyright plugin for full annotation/helper validation at static time (would subsume most of Phase 1).
- `RelatedManager[T]` protocol for proper M2M typing instead of `list[Model]`.
- Subclass hooks for users to register custom field-type → annotation mappings.

---

## Success criteria

- Every misuse listed in the "Where it falls down" analysis either:
  - is rejected by pyright/mypy with a clear diagnostic, **or**
  - raises `TypedModelError` at class-creation time with a message naming the model and field.
- Zero silent fallbacks (except where `STRICT_MODE=False` is explicitly opted into).
- All existing tests continue to pass (after migration in 3.2).
