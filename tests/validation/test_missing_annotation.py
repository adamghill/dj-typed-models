"""Tests for missing type annotation validation."""

import pytest
from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Char


def test_field_helper_without_type_annotation_raises_error():
    """Django field helper without type annotation raises error."""
    with pytest.raises(TypedModelError) as exc_info:

        class BadNoAnnotationModel(TypedModel):
            name = Char(max_length=50)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadNoAnnotationModel"
    assert error.field_name == "name"
    assert "is a Django field but has no type annotation" in str(error)
    assert "Add a type annotation like: name: str = Char(max_length=50)" in str(error)


def test_unannotated_bare_class_reference_raises_error():
    """Unannotated bare class reference raises error."""
    with pytest.raises(TypedModelError) as exc_info:

        class UnannotatedModel(TypedModel):
            email = models.EmailField
            url = models.URLField(max_length=300)

            class Meta:
                app_label = "test_app"

    assert "is a Django field but has no type annotation" in str(exc_info.value)
