"""Tests for forward reference resolution."""

import pytest
from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Char, ForeignKey


def test_undefined_model_is_reported_by_system_check():
    """A target that is never defined is reported by Django's system checks."""

    class MissingTargetModel(TypedModel):
        author: "NonExistentModel" = ForeignKey(on_delete=models.CASCADE)

        class Meta:
            app_label = "test_app"

    errors = MissingTargetModel._meta.get_field("author").check()

    assert "fields.E300" in [error.id for error in errors]


def test_unevaluable_annotation_raises_error():
    """An annotation that isn't a valid expression raises an error."""
    with pytest.raises(TypedModelError) as exc_info:

        class InvalidAnnotationModel(TypedModel):
            name: "str |"

            class Meta:
                app_label = "test_app"

    assert exc_info.value.model_name == "InvalidAnnotationModel"
    assert exc_info.value.field_name == "name"


def test_valid_forward_reference_works():
    """Valid forward references work correctly."""

    class AuthorModel(TypedModel):
        name: str = Char(max_length=100)

        class Meta:
            app_label = "test_app"

    class BookModel(TypedModel):
        author: AuthorModel = ForeignKey(AuthorModel, on_delete=models.CASCADE)

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in BookModel._meta.fields}
    assert isinstance(fields["author"], models.ForeignKey)
    assert fields["author"].remote_field.model == AuthorModel
