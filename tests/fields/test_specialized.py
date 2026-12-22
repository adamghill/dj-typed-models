"""Tests for specialized field types: JSON, Binary."""

from typing import Any

import pytest
from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import JSON, Binary


def test_json_field_creates_jsonfield():
    class JSONFieldModel(TypedModel):
        metadata: dict = JSON()

        class Meta:
            app_label = "test_app"

    field = JSONFieldModel._meta.get_field("metadata")
    assert isinstance(field, models.JSONField)


def test_json_field_with_dict_default():
    class JSONDictDefaultModel(TypedModel):
        metadata: dict = JSON(default={"key": "value"})

        class Meta:
            app_label = "test_app"

    field = JSONDictDefaultModel._meta.get_field("metadata")
    assert field.get_default() == {"key": "value"}


def test_json_field_with_list_default():
    class JSONListDefaultModel(TypedModel):
        tags: list = JSON(default=["tag1", "tag2"])

        class Meta:
            app_label = "test_app"

    field = JSONListDefaultModel._meta.get_field("tags")
    assert field.get_default() == ["tag1", "tag2"]


def test_binary_field_creates_binaryfield():
    class BinaryFieldModel(TypedModel):
        data: bytes = Binary()

        class Meta:
            app_label = "test_app"

    field = BinaryFieldModel._meta.get_field("data")
    assert isinstance(field, models.BinaryField)


def test_binary_field_with_default():
    class BinaryDefaultModel(TypedModel):
        data: bytes = Binary(default=b"test data")

        class Meta:
            app_label = "test_app"

    field = BinaryDefaultModel._meta.get_field("data")
    assert field.default == b"test data"


def test_dict_annotation_creates_jsonfield():
    """Test that dict annotation without helper creates JSONField."""

    class DictAnnotationModel(TypedModel):
        metadata: dict

        class Meta:
            app_label = "test_app"

    field = DictAnnotationModel._meta.get_field("metadata")
    assert isinstance(field, models.JSONField)


def test_list_annotation_raises_error():
    """Test that list annotation without args raises error."""

    with pytest.raises(TypedModelError):

        class ListAnnotationModel(TypedModel):
            tags: list

            class Meta:
                app_label = "test_app"


def test_dict_with_type_args_creates_jsonfield():
    """Test that dict[str, Any] annotation creates JSONField."""

    class DictTypeArgsModel(TypedModel):
        config: dict[str, Any]

        class Meta:
            app_label = "test_app"

    field = DictTypeArgsModel._meta.get_field("config")
    assert isinstance(field, models.JSONField)


def test_list_without_model_raises_error():
    """Test that list[str] annotation raises error."""

    with pytest.raises(TypedModelError):

        class ListTypeArgsModel(TypedModel):
            items: list[str]

            class Meta:
                app_label = "test_app"


def test_json_helper_with_list_type_args():
    class JSONListArgsModel(TypedModel, app_label="test_app"):
        tags: list[str] = JSON(default=list)

    assert isinstance(JSONListArgsModel._meta.get_field("tags"), models.JSONField)


def test_json_helper_with_dict_type_args():
    class JSONDictArgsModel(TypedModel, app_label="test_app"):
        counts: dict[str, int] = JSON(default=dict)

    assert isinstance(JSONDictArgsModel._meta.get_field("counts"), models.JSONField)
