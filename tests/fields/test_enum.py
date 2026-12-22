"""Tests for enum annotations."""

import enum

import pytest
from django.db import models

from dj_typed_models import Char, TypedModel
from dj_typed_models.errors import TypedModelError


class Status(models.TextChoices):
    DRAFT = "draft", "Not published"
    LIVE = "live", "Published"


class Priority(models.IntegerChoices):
    LOW = 1
    HIGH = 2


class Color(enum.StrEnum):
    RED = "red"


class Shape(enum.Enum):
    ROUND = "round"


def test_text_choices_creates_charfield():
    class TextChoicesModel(TypedModel, app_label="test_app"):
        status: Status = Status.DRAFT

    field = TextChoicesModel._meta.get_field("status")

    assert isinstance(field, models.CharField)
    assert field.max_length == 5
    assert field.choices == [("draft", "Not published"), ("live", "Published")]
    assert field.default == Status.DRAFT


def test_integer_choices_creates_integerfield():
    class IntegerChoicesModel(TypedModel, app_label="test_app"):
        priority: Priority | None

    field = IntegerChoicesModel._meta.get_field("priority")

    assert isinstance(field, models.IntegerField)
    assert field.choices == [(1, "Low"), (2, "High")]
    assert field.null is True


def test_python_str_enum_creates_charfield():
    class StrEnumModel(TypedModel, app_label="test_app"):
        color: Color

    assert StrEnumModel._meta.get_field("color").choices == [("red", "RED")]


def test_enum_with_helper_sets_choices():
    class EnumHelperModel(TypedModel, app_label="test_app"):
        status: Status = Char(max_length=20)

    field = EnumHelperModel._meta.get_field("status")

    assert field.max_length == 20
    assert field.choices == [("draft", "Not published"), ("live", "Published")]


def test_enum_without_storable_type_raises_error():
    with pytest.raises(TypedModelError, match="str or int members") as exc_info:

        class PlainEnumModel(TypedModel, app_label="test_app"):
            shape: Shape

    assert exc_info.value.model_name == "PlainEnumModel"
    assert exc_info.value.field_name == "shape"


def test_enum_default_of_another_type_raises_error():
    with pytest.raises(TypedModelError, match="Expected type: Status"):

        class WrongEnumDefaultModel(TypedModel, app_label="test_app"):
            status: Status = Color.RED
