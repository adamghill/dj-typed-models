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

## Nullable Fields

Using `Optional[T]` or `T | None` automatically sets `null=True` on the Django field:

```python
from typing import Optional
from dj_typed_models import TypedModel

class Person(TypedModel):
    name: str | None  # null=True, blank=False
    bio: Optional[str]  # null=True, blank=False
```

## Default Values

Standard Python default assignments work automatically:

```python
class Person(TypedModel):
    name: str
    age: int = 25  # Sets default=25 on the IntegerField
    active: bool = True  # Sets default=True on the BooleanField
```

## Field Docstrings

Docstrings placed below field definitions are automatically used as `help_text`:

```python
class Person(TypedModel):
    name: str
    """The full name of the person."""
    
    age: int = 25
    """Person's age in years."""
```

## Language Server Support

The library uses `typing.dataclass_transform` (PEP 681) to provide excellent IDE support:

- **pyright** (VS Code, Neovim)
- **ty** / **basedpyright** 
- **mypy**

This enables proper constructor autocompletion and type checking.

## Philosophy

This library focuses on doing one thing well: **converting type annotations to Django fields**. 

- No complex field functions
- No relationship field abstractions  
- No management commands
- Just simple, reliable type annotation conversion

The goal is to make Django model definition more Pythonic while maintaining full compatibility with Django's ORM.

## License

MIT License.