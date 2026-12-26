from __future__ import annotations

import datetime
import decimal
import uuid
from collections.abc import Callable, Mapping
from enum import Enum
from typing import TYPE_CHECKING, Any, Generic, Literal, TypeAlias, TypeVar, cast, overload

from django.db import models
from django.db.models.fields.files import FieldFile, ImageFieldFile

from dj_typed_models.errors import TypedModelError

if TYPE_CHECKING:
    # What django-stubs says that `gettext_lazy` returns
    from django.utils.functional import _StrPromise
else:
    from django.utils.functional import Promise as _StrPromise

# Text that can be translated
_Text: TypeAlias = str | _StrPromise

_T = TypeVar("_T")
_M = TypeVar("_M", bound=models.Model)
_E = TypeVar("_E", bound=Enum)

# ---------------------------------------------------------------------------
# Shared common kwargs used across all scalar fields
# ---------------------------------------------------------------------------
_NOTSET = models.NOT_PROVIDED


class NotProvided:
    """Sentinel class for optional parameters that provides better type safety than Any."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "NotProvided"


_NOT_PROVIDED = NotProvided()

# A default is a value, or a callable that returns one for each instance
_Default: TypeAlias = _T | Callable[[], _T] | NotProvided


def _field(
    field_class: type[models.Field], *, null: bool | NotProvided = _NOT_PROVIDED, **kwargs: Any
) -> models.Field:
    """Build a Django field, stripping NOT_PROVIDED defaults."""

    blank_explicitly_set = kwargs.get("blank") is not _NOT_PROVIDED and "blank" in kwargs
    null_explicitly_set = null is not _NOT_PROVIDED
    cleaned = {k: v for k, v in kwargs.items() if v is not _NOTSET and v is not _NOT_PROVIDED}

    if null is True:
        cleaned.setdefault("null", True)
    elif null is False:
        cleaned["null"] = False
    field = field_class(**cleaned)

    if blank_explicitly_set:
        cast(Any, field)._blank_explicitly_set = True

    if null_explicitly_set:
        cast(Any, field)._null_explicitly_set = True

    return field


# ---------------------------------------------------------------------------
# Scalar field helpers
# ---------------------------------------------------------------------------


def Char(
    *,
    max_length: int = 255,
    default: _Default[str] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> str:
    """CharField — short strings, max_length=255 by default."""

    return cast(
        str,
        _field(
            models.CharField,
            null=null,
            max_length=max_length,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Text(
    *,
    default: _Default[str] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> str:
    """TextField — large text."""

    return cast(
        str,
        _field(
            models.TextField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Integer(
    *,
    default: _Default[int] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> int:
    """IntegerField."""

    return cast(
        int,
        _field(
            models.IntegerField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def BigInteger(
    *,
    default: _Default[int] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> int:
    """BigIntegerField."""

    return cast(
        int,
        _field(
            models.BigIntegerField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def SmallInteger(
    *,
    default: _Default[int] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> int:
    """SmallIntegerField."""

    return cast(
        int,
        _field(
            models.SmallIntegerField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def PositiveInteger(
    *,
    default: _Default[int] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> int:
    """PositiveIntegerField."""

    return cast(
        int,
        _field(
            models.PositiveIntegerField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def PositiveSmallInteger(
    *,
    default: _Default[int] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> int:
    """PositiveSmallIntegerField."""

    return cast(
        int,
        _field(
            models.PositiveSmallIntegerField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def PositiveBigInteger(
    *,
    default: _Default[int] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> int:
    """PositiveBigIntegerField."""

    return cast(
        int,
        _field(
            models.PositiveBigIntegerField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Float(
    *,
    default: _Default[float] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> float:
    """FloatField."""

    return cast(
        float,
        _field(
            models.FloatField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Decimal(
    *,
    max_digits: int = 10,
    decimal_places: int = 2,
    default: _Default[decimal.Decimal | int | float] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> decimal.Decimal:
    """DecimalField, max_digits=10 and decimal_places=2 by default."""

    return cast(
        decimal.Decimal,
        _field(
            models.DecimalField,
            null=null,
            max_digits=max_digits,
            decimal_places=decimal_places,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Boolean(
    *,
    default: _Default[bool] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> bool:
    """BooleanField."""

    return cast(
        bool,
        _field(
            models.BooleanField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Email(
    *,
    max_length: int = 254,
    default: _Default[str] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> str:
    """EmailField."""

    return cast(
        str,
        _field(
            models.EmailField,
            null=null,
            max_length=max_length,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def URL(
    *,
    max_length: int = 200,
    default: _Default[str] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> str:
    """URLField."""

    return cast(
        str,
        _field(
            models.URLField,
            null=null,
            max_length=max_length,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Slug(
    *,
    max_length: int = 50,
    default: _Default[str] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = True,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> str:
    """SlugField, with an index by default."""

    return cast(
        str,
        _field(
            models.SlugField,
            null=null,
            max_length=max_length,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def IPAddress(
    *,
    protocol: Literal["both", "IPv4", "IPv6"] = "both",
    unpack_ipv4: bool = False,
    default: _Default[str] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> str:
    """GenericIPAddressField."""

    return cast(
        str,
        _field(
            models.GenericIPAddressField,
            null=null,
            protocol=protocol,
            unpack_ipv4=unpack_ipv4,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def DateTime(
    *,
    auto_now: bool = False,
    auto_now_add: bool = False,
    default: _Default[datetime.datetime] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> datetime.datetime:
    """DateTimeField."""

    return cast(
        datetime.datetime,
        _field(
            models.DateTimeField,
            null=null,
            auto_now=auto_now,
            auto_now_add=auto_now_add,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Date(
    *,
    auto_now: bool = False,
    auto_now_add: bool = False,
    default: _Default[datetime.date] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> datetime.date:
    """DateField."""

    return cast(
        datetime.date,
        _field(
            models.DateField,
            null=null,
            auto_now=auto_now,
            auto_now_add=auto_now_add,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Time(
    *,
    auto_now: bool = False,
    auto_now_add: bool = False,
    default: _Default[datetime.time] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> datetime.time:
    """TimeField."""

    return cast(
        datetime.time,
        _field(
            models.TimeField,
            null=null,
            auto_now=auto_now,
            auto_now_add=auto_now_add,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def Duration(
    *,
    default: _Default[datetime.timedelta] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> datetime.timedelta:
    """DurationField."""

    return cast(
        datetime.timedelta,
        _field(
            models.DurationField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def UUID(
    *,
    default: _Default[uuid.UUID] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> uuid.UUID:
    """UUIDField."""

    return cast(
        uuid.UUID,
        _field(
            models.UUIDField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def JSON(
    *,
    default: _Default[dict | list] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    encoder: Any = None,
    decoder: Any = None,
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> Any:
    """JSONField. The type isn't checked, because it can be a dict or a list."""

    return _field(
        models.JSONField,
        null=null,
        default=default,
        primary_key=primary_key,
        blank=blank,
        db_index=db_index,
        unique=unique,
        verbose_name=verbose_name,
        help_text=help_text,
        encoder=encoder,
        decoder=decoder,
        validators=validators or [],
        error_messages=error_messages,
        **kwargs,
    )


def Binary(
    *,
    default: _Default[bytes] = _NOT_PROVIDED,
    primary_key: bool = False,
    null: bool | NotProvided = _NOT_PROVIDED,
    blank: bool | NotProvided = _NOT_PROVIDED,
    db_index: bool = False,
    unique: bool = False,
    verbose_name: Any = _NOTSET,
    help_text: _Text = "",
    validators: list[Any] | None = None,
    error_messages: Mapping[str, _Text] | None = None,
    **kwargs: Any,
) -> bytes:
    """BinaryField."""

    return cast(
        bytes,
        _field(
            models.BinaryField,
            null=null,
            default=default,
            primary_key=primary_key,
            blank=blank,
            db_index=db_index,
            unique=unique,
            verbose_name=verbose_name,
            help_text=help_text,
            validators=validators or [],
            error_messages=error_messages,
            **kwargs,
        ),
    )


def File(
    *,
    upload_to: str | Callable[[Any, str], str] = "",
    storage: Any = None,
    max_length: int = 100,
    blank: bool | NotProvided = _NOT_PROVIDED,
    **kwargs: Any,
) -> FieldFile:
    """FileField. Use `blank=True` for an optional file."""

    return cast(
        FieldFile,
        _field(
            models.FileField,
            upload_to=upload_to,
            storage=storage,
            max_length=max_length,
            blank=blank,
            **kwargs,
        ),
    )


def Image(
    *,
    upload_to: str | Callable[[Any, str], str] = "",
    storage: Any = None,
    width_field: str | None = None,
    height_field: str | None = None,
    max_length: int = 100,
    blank: bool | NotProvided = _NOT_PROVIDED,
    **kwargs: Any,
) -> ImageFieldFile:
    """ImageField, which needs Pillow. Use `blank=True` for an optional image."""

    return cast(
        ImageFieldFile,
        _field(
            models.ImageField,
            upload_to=upload_to,
            storage=storage,
            width_field=width_field,
            height_field=height_field,
            max_length=max_length,
            blank=blank,
            **kwargs,
        ),
    )


def FilePath(
    *,
    path: str | Callable[[], str] = "",
    match: str | None = None,
    recursive: bool = False,
    allow_files: bool = True,
    allow_folders: bool = False,
    max_length: int = 100,
    default: _Default[str] = _NOT_PROVIDED,
    **kwargs: Any,
) -> str:
    """FilePathField."""

    return cast(
        str,
        _field(
            models.FilePathField,
            path=path,
            match=match,
            recursive=recursive,
            allow_files=allow_files,
            allow_folders=allow_folders,
            max_length=max_length,
            default=default,
            **kwargs,
        ),
    )


def Auto(*, primary_key: bool = True, **kwargs: Any) -> int:
    """AutoField."""

    return cast(int, _field(models.AutoField, primary_key=primary_key, **kwargs))


def BigAuto(*, primary_key: bool = True, **kwargs: Any) -> int:
    """BigAutoField."""

    return cast(int, _field(models.BigAutoField, primary_key=primary_key, **kwargs))


def SmallAuto(*, primary_key: bool = True, **kwargs: Any) -> int:
    """SmallAutoField."""

    return cast(int, _field(models.SmallAutoField, primary_key=primary_key, **kwargs))


def Generated(
    *, expression: Any, output_field: models.Field[Any, Any], db_persist: bool, **kwargs: Any
) -> Any:
    """GeneratedField. The type isn't checked, because it depends on the expression."""

    return _field(
        models.GeneratedField,
        expression=expression,
        output_field=output_field,
        db_persist=db_persist,
        **kwargs,
    )


def create_enum_field(enum: type[Enum], **options: Any) -> models.Field | None:
    """Create the field that stores an enum, or `None` if its values can't be stored."""

    values = [member.value for member in enum]

    if values and issubclass(enum, str):
        options.setdefault("max_length", max(len(value) for value in values))
        return _field(models.CharField, choices=get_enum_choices(enum), **options)

    if values and issubclass(enum, int):
        return _field(models.IntegerField, choices=get_enum_choices(enum), **options)

    # Django would store "Color.RED" instead of the value
    return None


def get_enum_choices(enum: type[Enum]) -> list[tuple[Any, Any]]:
    if issubclass(enum, models.Choices):
        return enum.choices

    return [(member.value, member.name) for member in enum]


def Choices(choices: type[_E], **kwargs: Any) -> _E:
    """The field for an enum: a CharField or an IntegerField, depending on its values."""

    field = create_enum_field(choices, **kwargs)

    if field is None:
        raise TypedModelError(
            f"Choices({choices.__name__}) needs an enum with str or int members.", value=choices
        )

    return cast(_E, field)


if TYPE_CHECKING:
    from django.db.models.fields.related_descriptors import ManyRelatedManager

    class Many(ManyRelatedManager[_M, Any]):  # pyright: ignore[reportGeneralTypeIssues]
        """The type of a many-to-many relationship: Django's manager for the related models."""
else:

    class Many(Generic[_M]):
        """The type of a many-to-many relationship: Django's manager for the related models."""


# ---------------------------------------------------------------------------
# Relationship helpers
# ---------------------------------------------------------------------------
# These return real Django field instances. The metaclass detects them via
# isinstance(value, models.Field) and uses them as-is, setting the 'to'
# argument from the annotation when not provided.


@overload
def ForeignKey(
    to: type[_M],
    *,
    on_delete: Any = models.CASCADE,
    related_name: str | None = None,
    related_query_name: str | None = None,
    to_field: str | None = None,
    db_constraint: bool = True,
    limit_choices_to: Any = None,
    **kwargs: Any,
) -> _M: ...


@overload
def ForeignKey(
    to: str,
    *,
    on_delete: Any = models.CASCADE,
    related_name: str | None = None,
    related_query_name: str | None = None,
    to_field: str | None = None,
    db_constraint: bool = True,
    limit_choices_to: Any = None,
    **kwargs: Any,
) -> Any: ...


@overload
def ForeignKey(
    *,
    on_delete: Any = models.CASCADE,
    related_name: str | None = None,
    related_query_name: str | None = None,
    to_field: str | None = None,
    db_constraint: bool = True,
    limit_choices_to: Any = None,
    **kwargs: Any,
) -> Any: ...


def ForeignKey(
    to: type[models.Model] | str | None = None,
    *,
    on_delete: Any = models.CASCADE,
    related_name: str | None = None,
    related_query_name: str | None = None,
    to_field: str | None = None,
    db_constraint: bool = True,
    limit_choices_to: Any = None,
    **kwargs: Any,
) -> Any:
    """ForeignKey — on_delete defaults to CASCADE. Target model inferred from annotation if not given."""

    target = to if to is not None else "__unset__"
    kw: dict[str, Any] = {"on_delete": on_delete, **kwargs}

    if related_name is not None:
        kw["related_name"] = related_name

    if related_query_name is not None:
        kw["related_query_name"] = related_query_name

    if to_field is not None:
        kw["to_field"] = to_field

    if not db_constraint:
        kw["db_constraint"] = db_constraint

    if limit_choices_to is not None:
        kw["limit_choices_to"] = limit_choices_to

    field = models.ForeignKey(target, **kw)

    if "null" in kwargs:
        cast(Any, field)._null_explicitly_set = True

    if "blank" in kwargs:
        cast(Any, field)._blank_explicitly_set = True

    return field


@overload
def OneToOne(
    to: type[_M],
    *,
    on_delete: Any = models.CASCADE,
    related_name: str | None = None,
    related_query_name: str | None = None,
    to_field: str | None = None,
    db_constraint: bool = True,
    limit_choices_to: Any = None,
    **kwargs: Any,
) -> _M: ...


@overload
def OneToOne(
    to: str,
    *,
    on_delete: Any = models.CASCADE,
    related_name: str | None = None,
    related_query_name: str | None = None,
    to_field: str | None = None,
    db_constraint: bool = True,
    limit_choices_to: Any = None,
    **kwargs: Any,
) -> Any: ...


@overload
def OneToOne(
    *,
    on_delete: Any = models.CASCADE,
    related_name: str | None = None,
    related_query_name: str | None = None,
    to_field: str | None = None,
    db_constraint: bool = True,
    limit_choices_to: Any = None,
    **kwargs: Any,
) -> Any: ...


def OneToOne(
    to: type[models.Model] | str | None = None,
    *,
    on_delete: Any = models.CASCADE,
    related_name: str | None = None,
    related_query_name: str | None = None,
    to_field: str | None = None,
    db_constraint: bool = True,
    limit_choices_to: Any = None,
    **kwargs: Any,
) -> Any:
    """OneToOneField — on_delete defaults to CASCADE. Target model inferred from annotation if not given."""

    target = to if to is not None else "__unset__"
    kw: dict[str, Any] = {"on_delete": on_delete, **kwargs}

    if related_name is not None:
        kw["related_name"] = related_name

    if related_query_name is not None:
        kw["related_query_name"] = related_query_name

    if to_field is not None:
        kw["to_field"] = to_field

    if not db_constraint:
        kw["db_constraint"] = db_constraint

    if limit_choices_to is not None:
        kw["limit_choices_to"] = limit_choices_to

    field = models.OneToOneField(target, **kw)

    if "null" in kwargs:
        cast(Any, field)._null_explicitly_set = True

    if "blank" in kwargs:
        cast(Any, field)._blank_explicitly_set = True

    return field


@overload
def ManyToMany(
    to: type[_M],
    *,
    through: type[models.Model] | str | None = None,
    through_fields: tuple[str, str] | None = None,
    related_name: str | None = None,
    related_query_name: str | None = None,
    limit_choices_to: Any = None,
    db_table: str | None = None,
    **kwargs: Any,
) -> Many[_M]: ...


@overload
def ManyToMany(
    to: str,
    *,
    through: type[models.Model] | str | None = None,
    through_fields: tuple[str, str] | None = None,
    related_name: str | None = None,
    related_query_name: str | None = None,
    limit_choices_to: Any = None,
    db_table: str | None = None,
    **kwargs: Any,
) -> Any: ...


@overload
def ManyToMany(
    *,
    through: type[models.Model] | str | None = None,
    through_fields: tuple[str, str] | None = None,
    related_name: str | None = None,
    related_query_name: str | None = None,
    limit_choices_to: Any = None,
    db_table: str | None = None,
    **kwargs: Any,
) -> Any: ...


def ManyToMany(
    to: type[models.Model] | str | None = None,
    *,
    through: type[models.Model] | str | None = None,
    through_fields: tuple[str, str] | None = None,
    related_name: str | None = None,
    related_query_name: str | None = None,
    limit_choices_to: Any = None,
    db_table: str | None = None,
    **kwargs: Any,
) -> Any:
    """ManyToManyField — target model inferred from Many[Model] annotation if not given."""

    target = to if to is not None else "__unset__"
    kw: dict[str, Any] = {**kwargs}

    if through is not None:
        kw["through"] = through

    if through_fields is not None:
        kw["through_fields"] = through_fields

    if related_name is not None:
        kw["related_name"] = related_name

    if related_query_name is not None:
        kw["related_query_name"] = related_query_name

    if limit_choices_to is not None:
        kw["limit_choices_to"] = limit_choices_to

    if db_table is not None:
        kw["db_table"] = db_table

    field = models.ManyToManyField(target, **kw)

    if "symmetrical" in kwargs:
        cast(Any, field)._symmetrical_explicitly_set = True

    return field


def GenericForeignKey(
    ct_field: str = "content_type", fk_field: str = "object_id", *, for_concrete_model: bool = True
) -> Any:
    """GenericForeignKey. Annotate it with the possible models, e.g. `Post | Photo | None`."""

    # Django can only import this after the apps are loaded
    from django.contrib.contenttypes import fields

    return fields.GenericForeignKey(ct_field, fk_field, for_concrete_model=for_concrete_model)


def CompositePrimaryKey(*field_names: str) -> Any:
    """CompositePrimaryKey. Annotate `pk` with a tuple of the fields' types."""

    return models.CompositePrimaryKey(*field_names)
