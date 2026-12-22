"""Tests for relationship target model validation."""

import pytest
from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import ForeignKey, Many, ManyToMany, OneToOne


def test_foreign_key_with_non_model_annotation_raises_error():
    """ForeignKey with str annotation raises error."""
    with pytest.raises(TypedModelError) as exc_info:

        class BadFKModel(TypedModel):
            author: str = ForeignKey(on_delete=models.CASCADE)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadFKModel"
    assert error.field_name == "author"
    assert error.annotation is str
    assert "could not infer target model from annotation" in str(error)


def test_one_to_one_with_non_model_annotation_raises_error():
    """OneToOne with int annotation raises error."""
    with pytest.raises(TypedModelError) as exc_info:

        class BadO2OModel(TypedModel):
            profile: int = OneToOne(on_delete=models.CASCADE)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadO2OModel"
    assert error.field_name == "profile"
    assert error.annotation is int
    assert "could not infer target model from annotation" in str(error)


def test_many_to_many_with_non_model_in_list_raises_error():
    """ManyToMany with non-Model in list raises error."""
    with pytest.raises(TypedModelError) as exc_info:

        class BadM2MModel(TypedModel):
            tags: Many[str] = ManyToMany()

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadM2MModel"
    assert error.field_name == "tags"
    assert "could not infer target model from annotation" in str(error)


def test_many_to_many_without_list_raises_error():
    """ManyToMany with a single Model raises error."""

    class SingleTarget(TypedModel, app_label="test_app"):
        name: str

    with pytest.raises(TypedModelError, match=r"Expected Many\[Model\]"):

        class SingleManyToManyModel(TypedModel, app_label="test_app"):
            tags: SingleTarget = ManyToMany()


def test_foreign_key_with_list_raises_error():
    """ForeignKey with a list of models raises error."""

    class ListTarget(TypedModel, app_label="test_app"):
        name: str

    with pytest.raises(TypedModelError, match="Expected Model"):

        class ListForeignKeyModel(TypedModel, app_label="test_app"):
            author: Many[ListTarget] = ForeignKey()
