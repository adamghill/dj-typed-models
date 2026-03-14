import datetime
import decimal
import uuid
from typing import Annotated, Any

from django.db import models


class FieldParams:
    """Stores Django field parameters to be extracted by the @model decorator."""

    def __init__(self, **kwargs: Any):
        self.kwargs = kwargs


class Char:
    def __new__(
        cls,
        *,
        max_length: int = 255,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> type[str]:
        return Annotated[
            str,
            FieldParams(
                max_length=max_length,
                default=default,
                null=null,
                blank=blank,
                db_index=db_index,
                unique=unique,
            ),
        ]  # type: ignore


class Text:
    def __new__(
        cls,
        *,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> type[str]:
        return Annotated[
            str,
            FieldParams(default=default, null=null, blank=blank, db_index=db_index, unique=unique),
        ]  # type: ignore


class Integer:
    def __new__(
        cls,
        *,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> type[int]:
        return Annotated[
            int,
            FieldParams(default=default, null=null, blank=blank, db_index=db_index, unique=unique),
        ]  # type: ignore


class Boolean:
    def __new__(
        cls,
        *,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        db_index: bool = False,
    ) -> type[bool]:
        return Annotated[bool, FieldParams(default=default, null=null, db_index=db_index)]  # type: ignore


# --- Handled "Dangerous" Fields ---


class DecimalField:
    def __new__(
        cls,
        *,
        max_digits: int,
        decimal_places: int,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> type[decimal.Decimal]:
        return Annotated[
            decimal.Decimal,
            FieldParams(
                max_digits=max_digits,
                decimal_places=decimal_places,
                default=default,
                null=null,
                blank=blank,
                db_index=db_index,
                unique=unique,
            ),
        ]  # type: ignore


class Uuid:
    def __new__(
        cls,
        *,
        primary_key: bool = False,
        default: Any = models.NOT_PROVIDED,
        editable: bool = True,
        unique: bool = False,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
    ) -> type[uuid.UUID]:
        return Annotated[
            uuid.UUID,
            FieldParams(
                primary_key=primary_key,
                default=default,
                editable=editable,
                unique=unique,
                null=null,
                blank=blank,
                db_index=db_index,
            ),
        ]  # type: ignore


class Time:
    def __new__(
        cls,
        *,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> type[datetime.time]:
        return Annotated[
            datetime.time,
            FieldParams(
                default=default,
                null=null,
                blank=blank,
                db_index=db_index,
                unique=unique,
            ),
        ]  # type: ignore


class Date:
    def __new__(
        cls,
        *,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> type[datetime.date]:
        return Annotated[
            datetime.date,
            FieldParams(
                default=default,
                null=null,
                blank=blank,
                db_index=db_index,
                unique=unique,
            ),
        ]  # type: ignore


class DateTime:
    def __new__(
        cls,
        *,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> type[datetime.datetime]:
        return Annotated[
            datetime.datetime,
            FieldParams(
                default=default,
                null=null,
                blank=blank,
                db_index=db_index,
                unique=unique,
            ),
        ]  # type: ignore


class Float:
    def __new__(
        cls,
        *,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> type[float]:
        return Annotated[
            float,
            FieldParams(
                default=default,
                null=null,
                blank=blank,
                db_index=db_index,
                unique=unique,
            ),
        ]  # type: ignore


class Binary:
    def __new__(
        cls,
        *,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> type[bytes]:
        return Annotated[
            bytes,
            FieldParams(
                default=default,
                null=null,
                blank=blank,
                db_index=db_index,
                unique=unique,
            ),
        ]  # type: ignore


class Choices:
    def __new__(
        cls,
        *,
        choices: Any = models.NOT_PROVIDED,
        max_length: int | None = None,
        default: Any = models.NOT_PROVIDED,
        null: bool = False,
        blank: bool = False,
        db_index: bool = False,
        unique: bool = False,
    ) -> Any:
        return Annotated[
            Any,
            FieldParams(
                choices=choices,
                max_length=max_length,
                default=default,
                null=null,
                blank=blank,
                db_index=db_index,
                unique=unique,
            ),
        ]  # type: ignore
