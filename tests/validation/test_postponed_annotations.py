"""Tests for models in a module that uses `from __future__ import annotations`."""

from __future__ import annotations

import datetime

import pytest
from django.db import models

from dj_typed_models import Many, TypedModel
from dj_typed_models.errors import TypedModelError


def test_postponed_scalar_annotations():
    class PostponedScalars(TypedModel, app_label="test_app"):
        name: str
        age: int | None
        created: datetime.datetime

    assert isinstance(PostponedScalars._meta.get_field("name"), models.CharField)
    assert PostponedScalars._meta.get_field("age").null is True
    assert isinstance(PostponedScalars._meta.get_field("created"), models.DateTimeField)


def test_postponed_relationship_annotation():
    class PostponedTarget(TypedModel, app_label="test_app"):
        name: str

    class PostponedSource(TypedModel, app_label="test_app"):
        target: PostponedTarget
        parent: PostponedSource | None

    assert PostponedSource._meta.get_field("target").related_model is PostponedTarget
    assert PostponedSource._meta.get_field("parent").related_model is PostponedSource


def test_postponed_quoted_reference_to_later_model():
    class PostponedBook(TypedModel, app_label="test_app"):
        author: "PostponedAuthor"
        tags: Many["PostponedAuthor"]

    class PostponedAuthor(TypedModel, app_label="test_app"):
        name: str

    assert PostponedBook._meta.get_field("author").related_model is PostponedAuthor
    assert PostponedBook._meta.get_field("tags").related_model is PostponedAuthor


def test_postponed_unquoted_undefined_name_raises_error():
    with pytest.raises(TypedModelError, match="'strr' is not defined") as exc_info:

        class PostponedTypo(TypedModel, app_label="test_app"):
            name: strr

    assert exc_info.value.field_name == "name"


def test_postponed_annotation_ignores_a_field_with_the_name_of_its_module():
    class PostponedHidden(TypedModel, app_label="test_app"):
        datetime: datetime.datetime | None = None
        date: datetime.date | None = None

    assert isinstance(PostponedHidden._meta.get_field("datetime"), models.DateTimeField)
    assert type(PostponedHidden._meta.get_field("date")) is models.DateField
