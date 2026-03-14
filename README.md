# dj-typed-models

## Overview

`dj-typed-models` provides a way to define Django ORM models using Python type hints. After defining your models with type annotations, it seamlessly appears to Django like a normal model.

## Installation

```bash
uv add dj-typed-models
```

## Usage

Both a subclass and a decorator-based approach are supported.

### Subclass

Similar to `django.db.models.Model`, you instead inherit from `dj_typed_models.models.Model`.

```python
from dj_typed_models import TypedModel

class MyModel(TypedModel):
    is_human: bool
    age: int = 10
```

Behind the scenes, this appears to Django like this equivalent Django model:

```python
from django.db import models

class MyModel(models.Model):
    is_human = models.BooleanField()
    age = models.IntegerField(default=10)
```

### Decorator

There is also a decorator-based approach. You can also pass Django `Meta` options directly to the decorator.

```python
from dj_typed_models import typed_model

@typed_model(db_table="custom_table_name", app_label="my_app")
class MyModel:
    is_human: bool
    age: int = 10
```

### Nullable Fields

Using `Optional` or the union operator `| None` will automatically set `null=True` on the Django field.

```python
from typing import Optional
from dj_typed_models import TypedModel

class MyModel(TypedModel):
    name: str | None  # Sets null=True, blank=False
    bio: Optional[str]  # Sets null=True, blank=False
```

### Field Docstrings

Docstrings placed immediately below a field definition are automatically used as the `help_text` for that Django field.

```python
from dj_typed_models import TypedModel

class MyModel(TypedModel):
    name: str
    """The full name of the user."""
    
    age: int = 18
    """The user's age in years."""
```

### Supported Field Types

| Python Type | Django Field | Note |
|-------------|--------------|------|
| `str` | `CharField` | `max_length=255` by default |
| `int` | `IntegerField` | |
| `float` | `FloatField` | |
| `bool` | `BooleanField` | |
| `datetime.date` | `DateField` | |
| `datetime.time` | `TimeField` | |
| `datetime.datetime` | `DateTimeField` | |
| `decimal.Decimal` | `DecimalField` | `max_digits=10, decimal_places=2` by default |
| `uuid.UUID` | `UUIDField` | |
| `bytes` | `BinaryField` | |
| `enum.Enum` | `CharField` | Automatically extracts choices |
| `dict` | `JSONField` | |
| `list` | `JSONField` | |

### Fields

If you need to pass options to the field, you can use a custom field type.

```python
from dj_typed_models import TypedModel
from dj_typed_models.fields import Char, Integer

class MyModel(TypedModel):
    name: Char(max_length=255)
    age: Integer(default=10)
```

## Language Servers

The library is designed to work with modern IDEs and language servers by using `typing.dataclass_transform` (PEP 681). It is explicitly tested against:

- [pyright](https://github.com/microsoft/pyright)
- [ty](https://github.com/astral-sh/ty) / [basedpyright](https://github.com/detachhead/basedpyright)
- [mypy](https://github.com/python/mypy)

## License

This project is licensed under the terms of the MIT license.