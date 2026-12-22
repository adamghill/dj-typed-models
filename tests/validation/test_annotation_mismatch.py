"""Tests for annotation/field helper compatibility validation."""

import pytest
from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Char, Integer


def test_incompatible_annotation_and_helper_raises_error():
    """Char helper with int annotation raises TypedModelError."""
    with pytest.raises(TypedModelError) as exc_info:

        class BadModel(TypedModel):
            name: int = Char(max_length=50)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadModel"
    assert error.field_name == "name"
    assert error.annotation is int
    assert isinstance(error.value, models.CharField)
    assert "annotation 'int' is incompatible with field type 'CharField'" in str(error)


def test_compatible_annotation_and_helper_works():
    """Matching types work fine."""

    class GoodModel(TypedModel):
        name: str = Char(max_length=50)
        age: int = Integer(default=18)

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in GoodModel._meta.fields}
    assert isinstance(fields["name"], models.CharField)
    assert isinstance(fields["age"], models.IntegerField)


def test_optional_annotation_with_compatible_helper_works():
    """Optional[T] annotations are unwrapped correctly."""

    class OptionalModel(TypedModel):
        name: str | None = Char(max_length=50)

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in OptionalModel._meta.fields}
    assert isinstance(fields["name"], models.CharField)
    assert fields["name"].null is True
