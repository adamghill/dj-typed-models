"""Example usage that each type checker is run on.

A line that ends with `# error` must be reported by every checker, and `# error: mypy, pyright`
only by those. Any other line must not be reported.
"""

import datetime
import decimal
import uuid
from typing import TYPE_CHECKING, ClassVar, assert_type, cast

from django.contrib import admin
from django.db.models import (
    DateTimeField,
    IntegerChoices,
    IntegerField,
    Manager,
    Model,
    QuerySet,
    TextChoices,
)
from django.db.models.fields.files import FieldFile, ImageFieldFile
from django.utils.translation import gettext_lazy as _

from dj_typed_models import (
    JSON,
    URL,
    UUID,
    BigAuto,
    BigInteger,
    Binary,
    Boolean,
    Char,
    Choices,
    CompositePrimaryKey,
    Date,
    DateTime,
    Decimal,
    Duration,
    Email,
    File,
    FilePath,
    Float,
    ForeignKey,
    Generated,
    GenericForeignKey,
    Image,
    Integer,
    IPAddress,
    Many,
    ManyToMany,
    PositiveBigInteger,
    PositiveInteger,
    PositiveSmallInteger,
    Slug,
    SmallInteger,
    Text,
    Time,
    TypedModel,
)

if TYPE_CHECKING:
    from django.db.models.fields.related_descriptors import RelatedManager


class Tag(TypedModel):
    name: str
    posts: "ClassVar[RelatedManager[Post]]"


class Author(TypedModel, db_table="authors", ordering=["name"]):
    name: str = Char(max_length=50)
    bio: str | None = None


class Post(TypedModel):
    title: str
    author: Author
    editor: Author | None = ForeignKey(related_name="edited")
    views: int = Integer(default=0)
    tags: Many[Tag] = ManyToMany()


class Token(TypedModel):
    id: uuid.UUID = UUID(primary_key=True, default=uuid.uuid4)
    created: datetime.datetime = DateTime(default=datetime.datetime.now)
    price: decimal.Decimal = Decimal(default=0)


class Status(TextChoices):
    DRAFT = "draft"
    LIVE = "live"


class DocumentManager(Manager["Document"]):
    def live(self) -> "QuerySet[Document]":
        return self.filter(status=Status.LIVE)


class Document(TypedModel):
    id: int = BigAuto()
    status: Status = Choices(Status, default=Status.DRAFT)
    file: FieldFile = File(upload_to="files")
    cover: ImageFieldFile = Image(blank=True)
    pages: int = 0
    sheets: int = Generated(expression="pages", output_field=IntegerField(), db_persist=True)
    object_id: int = 0
    target: Post | Author | None = GenericForeignKey()

    objects = DocumentManager()


class Line(TypedModel):
    pk: tuple[int, int] = CompositePrimaryKey("post_id", "number")
    post: Post
    number: int


class TimeStamped(Model):
    created = DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class Genre(TypedModel, TimeStamped):
    name: str


class Settings(TypedModel):
    options: dict = JSON(default=dict)
    counts: dict[str, int] | None = JSON(default={"a": 1})
    sizes: list[int] = JSON(default=list)
    names: list[str] | None = JSON(null=True)


class Level(IntegerChoices):
    UNKNOWN = 0
    HIGH = 1


class Ticket(TypedModel):
    level: Level = cast(Level, PositiveSmallInteger(default=Level.UNKNOWN))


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

# Many-to-many relationships are managers
post.tags.add(Tag(name="python"))
assert_type(post.tags.all(), QuerySet[Tag])
assert_type(post.tags.filter(name="python").first(), Tag | None)
assert_type(Tag(name="python").posts.all(), QuerySet[Post])
post.tags.add("python")  # error
post.tags.append(Tag(name="python"))  # error
list(post.tags)  # error

# Enums, files and custom managers
document = Document(id=1, status=Status.LIVE)
assert_type(document.status, Status)
document.status.label.upper()
document.file.url.upper()
assert_type(document.cover.width, int)
assert_type(Document.objects.live().first(), Document | None)
Document.objects.get().status.label.upper()
Document.objects.alive()  # error

# Composite primary keys are tuples
assert_type(Line.objects.get().pk, tuple[int, int])

# Generic foreign keys are one of the annotated models
assert_type(document.target, Post | Author | None)
document.target.title  # error

if isinstance(document.target, Post):
    document.target.title.upper()

# Abstract models that aren't typed can be another base
assert_type(Genre(name="Folk").created, datetime.datetime)
assert_type(Genre.objects.get(), Genre)
Genre()  # error

# JSON is a dict or a list
assert_type(Settings().options, dict)
assert_type(Settings().sizes, list[int])
assert_type(Settings(counts=None).counts, dict[str, int] | None)

# An enum in another field than the one from `Choices` needs a cast
assert_type(Ticket(level=Level.HIGH).level, Level)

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
    photo: str = File()  # error
    state: Status = Char()  # error
    name: str = Integer()  # error


# Known limitations: these work, but type checkers can't see that
post.author_id  # error
Post(id=1, title="Hello", author=author)  # error
Post(title="Hello", author_id=1)  # error
Genre(name="Folk", created=datetime.datetime.now())  # error


class SmallLevel(TypedModel):
    level: Level = PositiveSmallInteger(default=Level.UNKNOWN)  # error


class Label(TimeStamped, TypedModel):  # error: mypy, pyright
    name: str


class Shelf(TypedModel):
    name: str

    class Meta:  # error: pyright
        ordering = ["name"]


admin.site.register((Author, Post))
admin.site.register([Author, Post])  # error: mypy


# A default can be a function
def get_text() -> str:
    return "text"


def get_status() -> Status:
    return Status.LIVE


class CallableDefaults(TypedModel):
    char: str = Char(default=get_text)
    text: str = Text(default=get_text)
    email: str = Email(default=get_text)
    url: str = URL(default=get_text)
    slug: str = Slug(default=get_text)
    ip: str = IPAddress(default=get_text)
    path: str = FilePath(default=get_text)
    integer: int = Integer(default=lambda: 1)
    big: int = BigInteger(default=lambda: 1)
    small: int = SmallInteger(default=lambda: 1)
    positive: int = PositiveInteger(default=lambda: 1)
    positive_big: int = PositiveBigInteger(default=lambda: 1)
    positive_small: int = PositiveSmallInteger(default=lambda: 1)
    number: float = Float(default=lambda: 1.5)
    price: decimal.Decimal = Decimal(default=lambda: decimal.Decimal(1))
    boolean: bool = Boolean(default=lambda: True)
    created: datetime.datetime = DateTime(default=datetime.datetime.now)
    day: datetime.date = Date(default=datetime.date.today)
    time: datetime.time = Time(default=lambda: datetime.time(12))
    duration: datetime.timedelta = Duration(default=datetime.timedelta)
    uid: uuid.UUID = UUID(default=uuid.uuid4)
    data: bytes = Binary(default=lambda: b"data")
    options: dict = JSON(default=dict)
    status: Status = Choices(Status, default=get_status)
    author: Author = ForeignKey(default=lambda: 1)
    file: FieldFile = File(default=get_text)


CallableDefaults()


class BadCallableDefaults(TypedModel):
    char: str = Char(default=lambda: 1)  # error
    text: str = Text(default=lambda: 1)  # error
    email: str = Email(default=lambda: 1)  # error
    url: str = URL(default=lambda: 1)  # error
    slug: str = Slug(default=lambda: 1)  # error
    ip: str = IPAddress(default=lambda: 1)  # error
    path: str = FilePath(default=lambda: 1)  # error
    integer: int = Integer(default=get_text)  # error
    big: int = BigInteger(default=get_text)  # error
    small: int = SmallInteger(default=get_text)  # error
    positive: int = PositiveInteger(default=get_text)  # error
    positive_big: int = PositiveBigInteger(default=get_text)  # error
    positive_small: int = PositiveSmallInteger(default=get_text)  # error
    number: float = Float(default=get_text)  # error
    price: decimal.Decimal = Decimal(default=get_text)  # error
    boolean: bool = Boolean(default=get_text)  # error
    created: datetime.datetime = DateTime(default=get_text)  # error
    day: datetime.date = Date(default=get_text)  # error
    time: datetime.time = Time(default=get_text)  # error
    duration: datetime.timedelta = Duration(default=get_text)  # error
    uid: uuid.UUID = UUID(default=get_text)  # error
    data: bytes = Binary(default=get_text)  # error
    options: dict = JSON(default=get_text)  # error


# Text can be translated
class Translated(TypedModel, verbose_name=_("thing"), verbose_name_plural=_("things")):
    name: str = Char(
        verbose_name=_("name"),
        help_text=_("The name to show."),
        error_messages={"blank": _("Enter a name."), "unique": "Taken."},
    )
    author: Author = ForeignKey(verbose_name=_("author"), help_text=_("Who wrote it."))
    status: Status = Choices(Status, help_text=_("Is it live?"))


class BadTranslated(TypedModel):
    name: str = Char(help_text=1)  # error
    title: str = Char(error_messages={"blank": 1})  # error
