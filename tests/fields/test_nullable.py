"""Tests for nullable field handling across all field types."""

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import Char, Integer


def test_optional_annotation_sets_null_true():
    class OptionalAnnotationModel(TypedModel):
        name: str | None = Char(max_length=50)

        class Meta:
            app_label = "test_app"

    field = OptionalAnnotationModel._meta.get_field("name")
    assert isinstance(field, models.CharField)
    assert field.null is True


def test_optional_string_field_with_explicit_null():
    class OptionalStringNullModel(TypedModel):
        bio: str | None = Char(max_length=50, null=True)

        class Meta:
            app_label = "test_app"

    field = OptionalStringNullModel._meta.get_field("bio")
    assert field.null is True


def test_optional_integer_field_sets_null_true():
    class OptionalIntegerNullModel(TypedModel):
        count: int | None = Integer()

        class Meta:
            app_label = "test_app"

    field = OptionalIntegerNullModel._meta.get_field("count")
    assert isinstance(field, models.IntegerField)
    assert field.null is True


def test_non_nullable_field_has_null_false():
    class NonNullableFieldModel(TypedModel):
        name: str = Char(max_length=50)

        class Meta:
            app_label = "test_app"

    field = NonNullableFieldModel._meta.get_field("name")
    assert field.null is False


def test_explicit_null_true_on_non_optional():
    """Test that explicit null=True works even without Optional annotation."""

    class ExplicitNullTrueModel(TypedModel):
        name: str = Char(max_length=50, null=True)

        class Meta:
            app_label = "test_app"

    field = ExplicitNullTrueModel._meta.get_field("name")
    assert field.null is True
