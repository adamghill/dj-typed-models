"""Tests for forward reference resolution."""

import pytest
from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import ForeignKey


def test_unresolved_forward_reference_raises_error():
    """Unresolved forward reference to non-existent model raises error."""
    with pytest.raises(TypedModelError) as exc_info:

        class BadForwardRefModel(TypedModel):
            author: "NonExistentModel" = ForeignKey(on_delete=models.CASCADE)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadForwardRefModel"
    assert error.field_name == "author"
    assert "could not infer target model from annotation" in str(error)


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


# Import needed for the test above
from dj_typed_models.fields import Char
