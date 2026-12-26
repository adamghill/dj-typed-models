"""Tests that helpers have the same defaults as Django's fields, so that converting a model doesn't change it."""

import pytest
from django.contrib.contenttypes.fields import GenericForeignKey
from django.db import models

import dj_typed_models
from dj_typed_models import Slug


class Size(models.TextChoices):
    SMALL = "s"
    LARGE = "large"


# The Django field for each helper, and the arguments that both need
HELPERS = {
    "Auto": (models.AutoField, (), {}),
    "BigAuto": (models.BigAutoField, (), {}),
    "BigInteger": (models.BigIntegerField, (), {}),
    "Binary": (models.BinaryField, (), {}),
    "Boolean": (models.BooleanField, (), {}),
    "Char": (models.CharField, (), {}),
    "CompositePrimaryKey": (models.CompositePrimaryKey, ("a", "b"), {}),
    "Date": (models.DateField, (), {}),
    "DateTime": (models.DateTimeField, (), {}),
    "Decimal": (models.DecimalField, (), {}),
    "Duration": (models.DurationField, (), {}),
    "Email": (models.EmailField, (), {}),
    "File": (models.FileField, (), {}),
    "FilePath": (models.FilePathField, (), {}),
    "Float": (models.FloatField, (), {}),
    "ForeignKey": (models.ForeignKey, ("shop.Author",), {"on_delete": models.CASCADE}),
    "Generated": (
        models.GeneratedField,
        (),
        {
            "expression": models.F("a"),
            "output_field": models.IntegerField(),
            "db_persist": True,
        },
    ),
    "IPAddress": (models.GenericIPAddressField, (), {}),
    "Image": (models.ImageField, (), {}),
    "Integer": (models.IntegerField, (), {}),
    "JSON": (models.JSONField, (), {}),
    "ManyToMany": (models.ManyToManyField, ("shop.Author",), {}),
    "OneToOne": (models.OneToOneField, ("shop.Author",), {"on_delete": models.CASCADE}),
    "PositiveBigInteger": (models.PositiveBigIntegerField, (), {}),
    "PositiveInteger": (models.PositiveIntegerField, (), {}),
    "PositiveSmallInteger": (models.PositiveSmallIntegerField, (), {}),
    "Slug": (models.SlugField, (), {}),
    "SmallAuto": (models.SmallAutoField, (), {}),
    "SmallInteger": (models.SmallIntegerField, (), {}),
    "Text": (models.TextField, (), {}),
    "Time": (models.TimeField, (), {}),
    "URL": (models.URLField, (), {}),
    "UUID": (models.UUIDField, (), {}),
}

# Django needs these to be set, so the helpers set them
INTENDED_DIFFERENCES = {
    "Auto": {"primary_key": True},
    "BigAuto": {"primary_key": True},
    "Char": {"max_length": 255},
    "Decimal": {"max_digits": 10, "decimal_places": 2},
    "SmallAuto": {"primary_key": True},
}

# These have a test of their own
OTHER_HELPERS = {"Choices", "GenericForeignKey"}

NOT_HELPERS = {"Many", "Model", "TypedModel", "TypedModelError"}


def deconstruct(field):
    # Without the name, which is None until the field is added to a model
    return field.deconstruct()[1:]


def test_every_helper_is_compared():
    assert set(HELPERS) | OTHER_HELPERS == set(dj_typed_models.__all__) - NOT_HELPERS


@pytest.mark.parametrize("name", HELPERS)
def test_helper_has_the_defaults_of_the_django_field(name):
    field_class, args, options = HELPERS[name]
    path, field_args, field_options = deconstruct(field_class(*args, **options))
    expected = (path, field_args, {**field_options, **INTENDED_DIFFERENCES.get(name, {})})

    assert deconstruct(getattr(dj_typed_models, name)(*args, **options)) == expected


def test_choices_has_the_defaults_of_the_django_field():
    expected = models.CharField(choices=Size.choices, max_length=5)

    assert deconstruct(dj_typed_models.Choices(Size)) == deconstruct(expected)


def test_generic_foreign_key_has_the_defaults_of_the_django_field():
    # It isn't in migrations, so there is no `deconstruct()` to compare
    field = dj_typed_models.GenericForeignKey()
    expected = GenericForeignKey()

    for name in ("ct_field", "fk_field", "for_concrete_model"):
        assert getattr(field, name) == getattr(expected, name)


@pytest.mark.parametrize(
    "options",
    [
        {"unique": True},
        {"primary_key": True},
        {"db_index": True},
        {"db_index": False},
        {"unique": True, "db_index": False},
        {"primary_key": True, "db_index": False},
    ],
    ids=str,
)
def test_slug_options_deconstruct_like_the_django_field(options):
    field = Slug(**options)
    expected = models.SlugField(**options)

    assert deconstruct(field) == deconstruct(expected)
    assert field.db_index is expected.db_index
