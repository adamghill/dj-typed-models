"""Tests for defaults that are functions, which Django calls for each instance."""

import datetime
import decimal
import itertools
import uuid

import pytest
from django.db import models
from django.db.migrations.writer import MigrationWriter
from django.db.models.fields.files import FieldFile, ImageFieldFile

import dj_typed_models
from dj_typed_models import Integer, TypedModel
from tests.shop.models import Category


class Status(models.TextChoices):
    DRAFT = "draft"
    LIVE = "live"


# Migrations can only refer to functions in a module
def get_text():
    return "text"


def get_number():
    return 1


def get_decimal():
    return decimal.Decimal(1)


def get_boolean():
    return True


def get_time():
    return datetime.time(12)


def get_bytes():
    return b"data"


def get_status():
    return Status.LIVE


# The Django field for each helper, the annotation, the default, and the arguments that both need
CHAR = {"max_length": 255}
HELPERS = {
    "BigInteger": (models.BigIntegerField, int, get_number, {}),
    "Binary": (models.BinaryField, bytes, get_bytes, {}),
    "Boolean": (models.BooleanField, bool, get_boolean, {}),
    "Char": (models.CharField, str, get_text, CHAR),
    "Date": (models.DateField, datetime.date, datetime.date.today, {}),
    "DateTime": (models.DateTimeField, datetime.datetime, datetime.datetime.now, {}),
    "Decimal": (
        models.DecimalField,
        decimal.Decimal,
        get_decimal,
        {"max_digits": 10, "decimal_places": 2},
    ),
    "Duration": (models.DurationField, datetime.timedelta, datetime.timedelta, {}),
    "Email": (models.EmailField, str, get_text, {}),
    "File": (models.FileField, FieldFile, get_text, {}),
    "FilePath": (models.FilePathField, str, get_text, {}),
    "Float": (models.FloatField, float, get_number, {}),
    "ForeignKey": (
        models.ForeignKey,
        Category,
        get_number,
        {"to": Category, "on_delete": models.CASCADE, "related_name": "+"},
    ),
    "IPAddress": (models.GenericIPAddressField, str, get_text, {}),
    "Image": (models.ImageField, ImageFieldFile, get_text, {}),
    "Integer": (models.IntegerField, int, get_number, {}),
    "JSON": (models.JSONField, dict, dict, {"blank": True}),
    "OneToOne": (
        models.OneToOneField,
        Category,
        get_number,
        {"to": Category, "on_delete": models.CASCADE, "related_name": "+"},
    ),
    "PositiveBigInteger": (models.PositiveBigIntegerField, int, get_number, {}),
    "PositiveInteger": (models.PositiveIntegerField, int, get_number, {}),
    "PositiveSmallInteger": (models.PositiveSmallIntegerField, int, get_number, {}),
    "Slug": (models.SlugField, str, get_text, {}),
    "SmallInteger": (models.SmallIntegerField, int, get_number, {}),
    "Text": (models.TextField, str, get_text, {}),
    "Time": (models.TimeField, datetime.time, get_time, {}),
    "URL": (models.URLField, str, get_text, {}),
    "UUID": (models.UUIDField, uuid.UUID, uuid.uuid4, {}),
}

# These have a test of their own, or can't have a default
OTHER_HELPERS = {
    "Auto",
    "BigAuto",
    "Choices",
    "CompositePrimaryKey",
    "Generated",
    "GenericForeignKey",
    "ManyToMany",
    "SmallAuto",
}


def test_every_helper_is_tested():
    exported = {name for name in dj_typed_models.__all__ if name not in {"Many", "TypedModelError"}}

    assert set(HELPERS) | OTHER_HELPERS | {"TypedModel"} == exported


def create_field(annotation, helper):
    class CallableDefault(TypedModel, app_label="test_app"):
        value: annotation = helper

    return CallableDefault._meta.get_field("value")


@pytest.mark.parametrize("name", HELPERS)
@pytest.mark.filterwarnings("ignore:Model 'test_app")
def test_field_migrates_like_the_django_field(name):
    field_class, annotation, default, options = HELPERS[name]
    field = create_field(annotation, getattr(dj_typed_models, name)(default=default, **options))
    expected = field_class(default=default, **options)

    assert field.default is default
    assert MigrationWriter.serialize(field) == MigrationWriter.serialize(expected)


@pytest.mark.filterwarnings("ignore:Model 'test_app")
def test_choices_migrates_like_the_django_field():
    field = create_field(Status, dj_typed_models.Choices(Status, default=get_status))
    expected = models.CharField(max_length=5, choices=Status.choices, default=get_status)

    assert MigrationWriter.serialize(field) == MigrationWriter.serialize(expected)
    assert field.model().value is Status.LIVE


def test_default_is_called_for_each_instance():
    numbers = itertools.count(1)

    class Numbered(TypedModel, app_label="test_app"):
        number: int = Integer(default=lambda: next(numbers))

    assert [Numbered().number, Numbered().number] == [1, 2]
