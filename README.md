# dj-typed-models

[![PyPI](https://img.shields.io/pypi/v/dj-typed-models)](https://pypi.org/project/dj-typed-models/)

Define Django models with Python type annotations.

> **Experimental:** this changes how Django models are normally written. The API may change before 1.0, and there are [known limitations](#known-limitations).

```python
from dj_typed_models import Char, ForeignKey, TypedModel


class Author(TypedModel):
    name: str = Char(max_length=100)
    bio: str | None = None


class Book(TypedModel, ordering=["title"]):
    title: str
    author: Author = ForeignKey(related_name="books")
    pages: int = 0
```

These are regular Django models. Migrations, the admin, forms and querysets work as usual. The difference is that editors and type checkers know that `book.title` is a `str` and `book.author` is an `Author`, without a plugin.

One rule: **the annotation is the Python type, and the value is configuration.**

## Installation

```bash
uv add dj-typed-models
```

OR

```bash
pip install dj-typed-models
```

Python 3.11+ and Django 5.2+ are supported. There is nothing to add to `INSTALLED_APPS`.

Also install [`django-stubs`](https://github.com/typeddjango/django-stubs) as a development dependency, so that type checkers understand the rest of Django, such as `Book.objects`. Its mypy plugin is optional. With it, mypy also knows `book.author_id` and checks the names in `Book.objects.filter()`.

## Field types

| Annotation | Django field | Notes |
| --- | --- | --- |
| `str` | `CharField` | `max_length=255` |
| `int` | `IntegerField` | |
| `float` | `FloatField` | |
| `bool` | `BooleanField` | |
| `decimal.Decimal` | `DecimalField` | `max_digits=10, decimal_places=2` |
| `datetime.datetime` | `DateTimeField` | |
| `datetime.date` | `DateField` | |
| `datetime.time` | `TimeField` | |
| `datetime.timedelta` | `DurationField` | |
| `uuid.UUID` | `UUIDField` | |
| `bytes` | `BinaryField` | |
| `dict`, `dict[str, int]` | `JSONField` | |
| `TextChoices`, or another `str` enum | `CharField` | Sets `choices`, and `max_length` to the longest value |
| `IntegerChoices`, or another `int` enum | `IntegerField` | Sets `choices` |
| `FieldFile` | `FileField` | From `django.db.models.fields.files` |
| `ImageFieldFile` | `ImageField` | From the same module. Needs Pillow |
| A model | `ForeignKey` | `on_delete=CASCADE` |
| `Many[Model]` | `ManyToManyField` | |

Any other annotation raises an error. A `ClassVar` is ignored.

A list isn't converted automatically. Use the `JSON` helper to store one: `sizes: list[int] = JSON(default=list)`.

### Optional fields

`| None` sets `null=True`, and an empty default sets `blank=True`:

```python
class Person(TypedModel):
    name: str
    nickname: str = ""
    height: int | None
    age: int | None = None
```

| Field | Can be `NULL` in the database | Can be left empty in forms |
| --- | --- | --- |
| `name: str` | No | No |
| `nickname: str = ""` | No | Yes |
| `height: int \| None` | Yes | No |
| `age: int \| None = None` | Yes | Yes |

An empty default is `None`, `""`, `{}`, `[]` or `b""`, the values that Django's validation counts as empty. `0` and `False` aren't.

- For optional text, use `str = ""`. With `str | None = ""`, the default is `""`, but a form that is left empty saves `NULL`.
- To decide for yourself, pass `blank` to a helper: `age: int | None = Integer(blank=True)`.
- Files and many-to-many relationships don't have an empty default, so they need `blank=True`.

Type checkers treat a field without a value as a required argument, so with `= None` you can also leave it out of `Person(name="Ada", height=170)`.

### Default values

```python
class Person(TypedModel):
    name: str = "Unknown"
    active: bool = True
    settings: dict = {}  # Copied for each instance
```

### Enums

A field that is annotated with an enum gives you members of that enum when it's loaded from the database or set by a form. In plain Django, it's a `str` or an `int`:

```python
from django.db import models

from dj_typed_models import Choices, TypedModel


class Status(models.TextChoices):
    DRAFT = "draft"
    LIVE = "live"


class Article(TypedModel):
    status: Status = Status.DRAFT
    previous: Status | None = Choices(Status, db_index=True)
```

Use the `Choices` helper to configure the field. A stored value that isn't in the enum is loaded unchanged.

### Help text

A string after a field is its `help_text`:

```python
class Person(TypedModel):
    name: str
    """The name to show on the profile page."""
```

## Field helpers

Use a helper to configure a field. It takes the same options as the Django field:

```python
import decimal
import uuid

from dj_typed_models import UUID, Char, Decimal, TypedModel


class Product(TypedModel):
    id: uuid.UUID = UUID(primary_key=True, default=uuid.uuid4)
    name: str = Char(max_length=100, unique=True)
    price: decimal.Decimal = Decimal(max_digits=8, decimal_places=2)
```

The helpers are `Auto`, `BigAuto`, `BigInteger`, `Binary`, `Boolean`, `Char`, `Choices`, `Date`, `DateTime`, `Decimal`, `Duration`, `Email`, `File`, `FilePath`, `Float`, `Generated`, `Image`, `Integer`, `IPAddress`, `JSON`, `PositiveBigInteger`, `PositiveInteger`, `PositiveSmallInteger`, `Slug`, `SmallAuto`, `SmallInteger`, `Text`, `Time`, `URL` and `UUID`.

### Files

```python
from django.db.models.fields.files import FieldFile

from dj_typed_models import File, TypedModel


class Report(TypedModel):
    file: FieldFile = File(upload_to="reports")
    appendix: FieldFile = File(upload_to="reports", blank=True)
```

An empty file is falsy, but never `None`, so `FieldFile | None` raises an error.

### Composite primary keys

Annotate `pk` with the types of the fields that it consists of:

```python
from dj_typed_models import CompositePrimaryKey, TypedModel


class Order(TypedModel):
    customer: str


class OrderLine(TypedModel):
    pk: tuple[int, int] = CompositePrimaryKey("order_id", "number")
    order: Order
    number: int
```

### Other fields

You can assign any Django field, including your own and those from other packages. Type checkers may report that the field isn't the annotated type. To avoid that, write a helper for it, which is a function that returns `Any`:

```python
from typing import Any

from django.db import models


class ColorField(models.CharField):
    pass


def Color(**kwargs: Any) -> Any:
    return ColorField(**kwargs)


class Theme(TypedModel):
    background: str = Color(max_length=7)
```

### Fields named after a module or type

A field hides a module or type with the same name from the annotations in the model. Import it under another name:

```python
import datetime as dt
import uuid as uuid_lib

from dj_typed_models import UUID, TypedModel


class Event(TypedModel):
    uuid: uuid_lib.UUID = UUID(default=uuid_lib.uuid4)
    datetime: dt.datetime | None = None
    date: dt.date | None = None
```

With `import uuid` and `uuid: uuid.UUID`, type checkers report an error. When the code runs on Python 3.14+, `TypedModelError` explains it. Older versions raise Python's own `AttributeError` or `TypeError` instead, because they evaluate the annotation before this package can check it, unless the module has `from __future__ import annotations`.

## Relationships

`ForeignKey`, `OneToOne` and `ManyToMany` get the related model from the annotation:

```python
from django.db import models

from dj_typed_models import ForeignKey, Many, ManyToMany, OneToOne, TypedModel


class Author(TypedModel):
    name: str


class Tag(TypedModel):
    name: str


class Post(TypedModel):
    author: Author  # A ForeignKey with on_delete=CASCADE
    editor: Author | None = ForeignKey(on_delete=models.SET_NULL, related_name="edited_posts")
    tags: Many[Tag] = ManyToMany(related_name="posts")


class Draft(TypedModel):
    post: Post = OneToOne()
```

A many-to-many attribute is a Django manager, with methods such as `post.tags.add()` and `post.tags.all()`, so it has its own type: `Many`. Assign `ManyToMany()` even without options, or type checkers expect `tags` as a constructor argument.

A many-to-many relationship from a model to itself is symmetrical, like Django's `ManyToManyField("self")`: if Ada is a friend of Grace, Grace is also a friend of Ada, and there is no reverse accessor. Pass `symmetrical=False` for a relationship in one direction:

```python
class Member(TypedModel):
    friends: "Many[Member]" = ManyToMany()
    following: "Many[Member]" = ManyToMany(symmetrical=False, related_name="followers")
```

Also pass it when you convert a field that used the model's name, such as `ManyToManyField("Member")`, because Django only makes `"self"` symmetrical. `makemigrations` doesn't notice the difference.

### Reverse relationships

Django adds these to the related model, so they aren't fields. To make type checkers aware of one, annotate it as a `ClassVar`, which doesn't create a field:

```python
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from django.db.models.fields.related_descriptors import RelatedManager


class Author(TypedModel):
    name: str
    books: "ClassVar[RelatedManager[Book]]"


class Book(TypedModel):
    author: Author = ForeignKey(related_name="books")
```

`RelatedManager` comes from `django-stubs`, and only exists for type checkers.

### Generic relationships

Annotate a `GenericForeignKey` with the models that it can point to, or with `models.Model | None` if it can be any model. Include `None`, because that's what Django returns when the object was deleted:

```python
from django.contrib.contenttypes.models import ContentType

from dj_typed_models import GenericForeignKey, TypedModel


class Photo(TypedModel):
    title: str


class Video(TypedModel):
    title: str


class Comment(TypedModel):
    content_type: ContentType
    object_id: int
    target: Photo | Video | None = GenericForeignKey("content_type", "object_id")
```

The annotation is only for type checkers: Django doesn't stop you from assigning another model.

### Models that are defined later

Use quotes to refer to the model itself, to a model that is defined later, or to a model in another app:

```python
class Page(TypedModel):
    parent: "Page | None" = ForeignKey(related_name="children")
    site: "Site"
    owner: "auth.User"


class Site(TypedModel):
    name: str
```

Put the quotes around the whole annotation: `"Page | None"`, not `"Page" | None`.

If a quoted model never gets defined, `manage.py check` reports it as `fields.E300`. An undefined name without quotes raises an error immediately, because it's probably a typo. The exception is a model's own name, which doesn't need quotes on Python 3.14+ or with `from __future__ import annotations`.

Ruff's `UP037` rule removes quotes that it considers unnecessary. Turn it off for your models if it removes these.

## Managers

A custom manager isn't a field, so it doesn't need an annotation:

```python
from django.db import models


class PostManager(models.Manager["Post"]):
    def live(self) -> "models.QuerySet[Post]":
        return self.filter(live=True)


class Post(TypedModel):
    live: bool = False

    objects = PostManager()
```

Type checkers know `Post.objects.live()`. With `objects = PostQuerySet.as_manager()`, they only know your methods after `.all()`: `Post.objects.all().live()`.

## Meta options

Set them as class arguments, in a `Meta` class, or both:

```python
class Person(TypedModel, db_table="people", ordering=["name"]):
    name: str

    class Meta:
        verbose_name_plural = "people"
```

An option in the model's own `Meta` wins over the same class argument. As in Django, a model without a `Meta` inherits the one from its abstract parent.

## Errors

Mistakes raise `TypedModelError` when the class is created. Each of these is an error:

```python
class Wrong(TypedModel):
    name: int = Char()  # The annotation doesn't match the helper
```

```python
class Wrong(TypedModel):
    name = Char()  # There is no annotation
```

```python
class Wrong(TypedModel):
    age: int = "old"  # The default doesn't match the annotation
```

```python
class Wrong(TypedModel):
    name: str | None = Char(null=False)  # The options contradict the annotation
```

```python
class Wrong(TypedModel):
    location: complex  # There is no field for this type
```

The error has `model_name`, `field_name`, `annotation` and `value` attributes.

## Type checkers

The test suite runs [ty](https://docs.astral.sh/ty/), [pyright](https://microsoft.github.io/pyright/) and [mypy](https://mypy-lang.org/) on example models. All three check attributes, constructor arguments, helper options, and that a helper matches its annotation, except for `JSON` and `Generated`, whose type depends on their options. Only ty checks the values of Meta options.

### Known limitations

These work when they run, but type checkers report them as errors:

- `post.author_id`
- `Post(id=1)`, unless the model declares it: `id: int = BigAuto()`
- `Post(author_id=1)`
- `Report(file=ContentFile(...))`. Use `report.file.save()` instead.
- `owner: "auth.User"`. Import the model and use `owner: User`, or `owner: User = ForeignKey(settings.AUTH_USER_MODEL)` for a custom user model.
- An enum in a field other than the `CharField` or `IntegerField` that `Choices` creates. Use `cast` from `typing`: `level: Level = cast(Level, PositiveSmallInteger(default=Level.LOW))`.
- `class Genre(TimeStampedModel, TypedModel)`, with another abstract model that has a `Meta`. Put `TypedModel` first. Its fields also aren't known as constructor arguments: `Genre(created=...)`.
- A `Meta` class in a model, in pyright only. Use class arguments instead, such as `class Person(TypedModel, ordering=["name"])`.
- `admin.site.register([Author, Book])`, in mypy only. Use a tuple instead of a list.

Type checkers also expect every field without a value as a constructor argument, although Django doesn't.

## Development

```bash
just sync   # Set up .venv and the git hooks
just check  # Lint, type-check and test
```

## License

[MIT](https://github.com/adamghill/dj-typed-models/blob/main/LICENSE)
