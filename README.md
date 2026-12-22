# dj-typed-models

## Overview

`dj-typed-models` provides a simple way to define Django ORM models using Python type hints. The library automatically converts type annotations into standard Django model fields at class creation time.

**This is the stripped-down foundation focused on the core feature: type annotations → Django fields.**

## Installation

```bash
uv add dj-typed-models
```

## Usage

Use `TypedModel` instead of Django's `models.Model`:

```python
from dj_typed_models import TypedModel

class Person(TypedModel):
    name: str
    age: int = 25
    email: str | None  # Automatically sets null=True
    
    class Meta:
        app_label = "myapp"
```

### Class Kwargs for Meta Options (Preferred)

You can also specify Meta options directly as class kwargs for cleaner syntax:

```python
from dj_typed_models import TypedModel

class Person(TypedModel, db_table="people", ordering=["name"]):
    name: str
    age: int = 25
    email: str | None
    
    class Meta:
        app_label = "myapp"
```

**Benefits of class kwargs:**
- IDE autocomplete for all Meta options
- Less boilerplate code
- Type validation for Meta option values
- Can be combined with inner `Meta` class (options set directly on the inner `Meta` win for conflicts)

Both approaches work and can be mixed as needed.

This automatically becomes equivalent to:

```python
from django.db import models

class Person(models.Model):
    name = models.CharField(max_length=255)
    age = models.IntegerField(default=25)
    email = models.CharField(max_length=255, null=True)
    
    class Meta:
        app_label = "myapp"
```

## Supported Field Types

Annotating with a Python type is enough for the common case:

| Python Type | Django Field | Notes |
|-------------|--------------|-------|
| `str` | `CharField` | `max_length=255` by default |
| `int` | `IntegerField` | |
| `float` | `FloatField` | |
| `bool` | `BooleanField` | |
| `datetime.date` | `DateField` | |
| `datetime.time` | `TimeField` | |
| `datetime.datetime` | `DateTimeField` | |
| `decimal.Decimal` | `DecimalField` | `max_digits=10, decimal_places=2` |
| `uuid.UUID` | `UUIDField` | |
| `bytes` | `BinaryField` | |
| `dict` | `JSONField` | |
| `list` | `JSONField` | |
| `enum.Enum` | `CharField` | Auto-extracts choices |
| Any `Model` subclass | `ForeignKey` | `on_delete=CASCADE` by default |
| `list[Model]` | `ManyToManyField` | |

## Nullable Fields

Using `T | None` automatically sets `null=True` on the Django field:

```python
class Person(TypedModel):
    name: str | None  # null=True
    age: int | None   # null=True
```

## Default Values

Standard Python default assignments work automatically:

```python
class Person(TypedModel):
    name: str
    age: int = 25        # Sets default=25 on the IntegerField
    active: bool = True  # Sets default=True on the BooleanField
```

Mutable defaults such as `metadata: dict = {}` are copied for each instance.

## Field Helpers

For additional field configuration, import helpers from `dj_typed_models`. The annotation remains the Python type; the helper on the value side carries configuration:

```python
from dj_typed_models import TypedModel, Char, Integer, Decimal, UUID, ForeignKey, ManyToMany, OneToOne
import uuid

class Article(TypedModel):
    title: str = Char(max_length=100)
    score: float = Decimal(max_digits=5, decimal_places=2)
    uid: uuid.UUID = UUID(primary_key=True, default=uuid.uuid4)

    class Meta:
        app_label = "myapp"
```

### Available scalar helpers

`Char`, `Text`, `Integer`, `BigInteger`, `SmallInteger`, `PositiveInteger`, `PositiveSmallInteger`, `PositiveBigInteger`, `Float`, `Decimal`, `Boolean`, `Email`, `URL`, `Slug`, `IPAddress`, `DateTime`, `Date`, `Time`, `Duration`, `UUID`, `JSON`, `Binary`

### Relationship helpers

Annotate with the related model type; use the helper on the value side for options:

```python
from dj_typed_models import TypedModel, ForeignKey, OneToOne, ManyToMany
from django.db import models

class Post(TypedModel):
    # Auto-inferred ForeignKey (CASCADE by default)
    author: Author

    # With explicit options
    category: Category = ForeignKey(on_delete=models.PROTECT, related_name="posts")

    # Nullable FK — null=True inferred from | None
    editor: Editor | None = ForeignKey(on_delete=models.SET_NULL)

    # ManyToMany — auto-inferred from list[Model]
    tags: list[Tag]

    # ManyToMany with options
    labels: list[Label] = ManyToMany(related_name="posts")

    # OneToOne
    profile: Profile = OneToOne(on_delete=models.CASCADE)

    class Meta:
        app_label = "myapp"
```

## Escape Hatch

For any case not covered by the helpers, assign a raw Django field directly:

```python
class Person(TypedModel):
    email: str = models.EmailField(unique=True, db_index=True)

    class Meta:
        app_label = "myapp"
```

## Validation & Error Handling

`dj-typed-models` includes comprehensive validation that catches common mistakes during model definition and provides clear, actionable error messages.

### Built-in Validation Features

#### 1. Annotation/Helper Compatibility
Ensures field helpers match their type annotations:

```python
# ❌ This will raise TypedModelError
class BadModel(TypedModel):
    name: int = Char(max_length=50)  # Char helper but int annotation
```

#### 2. Relationship Field Validation
Validates relationship fields have proper Model annotations:

```python
# ❌ This will raise TypedModelError
class BadModel(TypedModel):
    author: str = ForeignKey(on_delete=models.CASCADE)  # Must be Model type
```

#### 3. Missing Annotation Detection
Catches Django fields without type annotations:

```python
# ❌ This will raise TypedModelError
class BadModel(TypedModel):
    name = Char(max_length=50)  # Missing type annotation
```

#### 4. Default Value Validation
Ensures default values match their field annotations:

```python
# ❌ This will raise TypedModelError
class BadModel(TypedModel):
    name: str = Char(max_length=50, default=123)  # int default for str field
```

#### 5. Forward References
Models can refer to themselves, to models defined later, or to models in other apps:

```python
class BookModel(TypedModel):
    sequel: "BookModel | None"
    author: "AuthorModel" = ForeignKey(on_delete=models.PROTECT)  # Defined later in the same app
    owner: "auth.User"
```

Quotes mean "this model is defined later". If it never gets defined, `manage.py check` reports it as `fields.E300`.
Put them around the whole annotation: `"AuthorModel | None"`, not `"AuthorModel" | None`.

An undefined name without quotes raises an error immediately, so typos are caught:

```python
# ❌ This will raise TypedModelError on Python 3.14+ or with `from __future__ import annotations`
#    (otherwise Python raises its own NameError)
class BadModel(TypedModel):
    name: strr
```

In those same cases, a model can refer to itself without quotes.

Ruff's `UP037` rule removes quotes that it considers unnecessary. Turn it off for your models if it removes these.

#### 6. Unknown Type Validation
Unknown or unsupported type annotations always raise clear errors:

```python
# ❌ This will raise TypedModelError
class BadModel(TypedModel):
    custom_field: MyCustomType  # Unknown type
```

**Error message:**
```
Cannot determine Django field type for annotation 'MyCustomType'. 
Add explicit field assignment or use a supported type. 
Supported types include: str, int, float, bool, datetime, date, time, 
decimal.Decimal, uuid.UUID, bytes, dict, list, and Django Model classes.
```

### TypedModelError

All validation errors raise `TypedModelError` with detailed context including:
- Model name and field name
- Expected vs actual types
- Specific guidance for resolution

## Language Server Support

The library uses `typing.dataclass_transform` (PEP 681) to provide excellent IDE support:

- **pyright** (VS Code, Neovim)
- **ty** / **basedpyright**
- **mypy**

This enables proper constructor autocompletion and type checking.

## Philosophy

One rule: **the annotation is always the Python type, the value (if present) is always configuration.**

- `name: str` — zero config
- `name: str = Char(max_length=50)` — with config
- `author: Author` — auto FK
- `author: Author = ForeignKey(on_delete=PROTECT)` — FK with options

## License

MIT License.