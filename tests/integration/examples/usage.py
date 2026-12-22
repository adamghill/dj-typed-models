"""Example usage that each type checker is run on.

A line that ends with `# error` must be reported by every checker, and `# error: mypy, pyright`
only by those. Any other line must not be reported.
"""

import datetime
import decimal
import uuid
from typing import assert_type

from dj_typed_models import (
    JSON,
    UUID,
    Boolean,
    Char,
    DateTime,
    Decimal,
    Float,
    ForeignKey,
    Integer,
    IPAddress,
    ManyToMany,
    TypedModel,
)


class Tag(TypedModel):
    name: str


class Author(TypedModel, db_table="authors", ordering=["name"]):
    name: str = Char(max_length=50)
    bio: str | None = None


class Post(TypedModel):
    title: str
    author: Author
    editor: Author | None = ForeignKey(related_name="edited")
    views: int = Integer(default=0)
    tags: list[Tag] = ManyToMany()


class Token(TypedModel):
    id: uuid.UUID = UUID(primary_key=True, default=uuid.uuid4)
    created: datetime.datetime = DateTime(default=datetime.datetime.now)
    price: decimal.Decimal = Decimal(default=0)


author = Author(name="Ada")
post = Post(title="Hello", author=author)

# Attributes have the annotated type
assert_type(post.title, str)
assert_type(post.author.name, str)
assert_type(post.editor, Author | None)
assert_type(post.views, int)
assert_type(Token().id, uuid.UUID)
assert_type(Post.objects.get(pk=1), Post)

post.title.uper()  # error
post.editor.name  # error
post.titel  # error

# Implicit attributes
post.id
post.pk

# The constructor is checked
Post(title=123, author=author)  # error
Post(titel="Hello", author=author)  # error
Post(title="Hello")  # error


# Meta options are checked
class BadTable(TypedModel, db_table=42):  # error: ty
    name: str


# Helper defaults and options are checked
class BadDefaults(TypedModel):
    name: str = Char(default=42)  # error
    age: int = Integer(default="old")  # error
    rating: float = Float(default="good")  # error
    active: bool = Boolean(default="yes")  # error
    price: decimal.Decimal = Decimal(default="cheap")  # error
    data: dict = JSON(default="{}")  # error
    ip: str = IPAddress(protocol="IPv5")  # error


# The helper matches the annotation
class BadHelpers(TypedModel):
    age: int = Char()  # error
    name: str = Integer()  # error


# Known limitations: these work, but type checkers can't see that
post.author_id  # error
post.tags.add(Tag(name="python"))  # error
post.tags.all()  # error
Post(id=1, title="Hello", author=author)  # error
Post(title="Hello", author_id=1)  # error
